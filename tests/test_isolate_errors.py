#!/usr/bin/python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-only
"""
isolate_cpus() must keep going when single threads or IRQs cannot be moved.

procfs, the affinity syscalls and the /proc/irq writes are mocked, so these
tests do not need root and do not change the system.
"""

import builtins
import errno
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

if Path(__file__).parent.name == 'tests':
    sys.path.insert(0, str(Path(__file__).parent.parent))

from tuna import tuna

NR_CPUS = 4
ALL = {0, 1, 2, 3}


class Task(dict):
    def __init__(self, comm, threads=None):
        super().__init__()
        self.stat = {'comm': comm}
        if threads is not None:
            self['threads'] = threads


def fake_procfs(ps, irqs):
    procfs = mock.MagicMock()
    procfs.pidstats.return_value = ps
    procfs.cannot_set_affinity.return_value = False
    procfs.cannot_set_thread_affinity.return_value = False
    procfs.interrupts.return_value = irqs
    procfs.hexbitmask.side_effect = lambda cpus, nr: sorted(cpus)
    return procfs


class TestIsolateCpusErrors(unittest.TestCase):

    def run_isolate(self, ps, irqs, setaffinity, set_irq, read_irq=None):
        if read_irq is None:
            def read_irq(filename, nr_cpus):
                if filename == 'default_smp_affinity':
                    return list(ALL)
                return irqs[filename.split('/')[0]]['affinity']
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(tuna, 'procfs', fake_procfs(ps, irqs)), \
             mock.patch.object(tuna.os, 'sched_getaffinity', return_value=set(ALL)), \
             mock.patch.object(tuna.os, 'sched_setaffinity', side_effect=setaffinity), \
             mock.patch.object(tuna, 'set_irq_affinity', side_effect=set_irq), \
             mock.patch.object(tuna, 'parse_irq_affinity_filename', side_effect=read_irq), \
             mock.patch.object(tuna, 'set_irq_affinity_filename', return_value=True), \
             redirect_stdout(stdout), redirect_stderr(stderr):
            result = tuna.isolate_cpus([3], NR_CPUS)
        return result, stdout.getvalue(), stderr.getvalue()

    def test_thread_eperm_and_ebusy_continue(self):
        """A thread that refuses the new affinity does not stop isolation"""
        ps = mock.MagicMock()
        tasks = {100: Task('app', {101: Task('locked'), 102: Task('busy'), 103: Task('worker')})}
        ps.keys.return_value = list(tasks)
        ps.__getitem__.side_effect = tasks.__getitem__
        moved = {}

        def setaffinity(tid, cpus):
            if tid == 101:
                raise OSError(errno.EPERM, 'Operation not permitted')
            if tid == 102:
                raise OSError(errno.EBUSY, 'Device or resource busy')
            moved[tid] = set(cpus)

        _, stdout, _ = self.run_isolate(ps, {}, setaffinity, lambda irq, mask: True)
        self.assertEqual(moved, {100: {0, 1, 2}, 103: {0, 1, 2}})
        self.assertIn('Unable to isolate tid 101 [locked]', stdout)
        self.assertIn('Unable to isolate tid 102 [busy]', stdout)

    def test_unmovable_irqs_reported_once(self):
        """IRQs whose affinity cannot be changed are listed in one warning"""
        ps = mock.MagicMock()
        ps.keys.return_value = []
        irqs = {'30': {'affinity': [0, 1, 2, 3]},
                '31': {'affinity': [3]},
                '32': {'affinity': [0, 1, 2, 3]},
                '33': {'affinity': [0]},
                'LOC': {}}
        written = {}

        def set_irq(irq, mask):
            if irq == 30:
                return False   # e.g. managed IRQ, error reported on close()
            if irq == 31:
                raise OSError(errno.EIO, 'Input/output error')
            written[irq] = mask
            return True

        (_, previous_irqs), _, stderr = self.run_isolate(ps, irqs, lambda t, c: None, set_irq)
        self.assertEqual(written, {32: [0, 1, 2]})
        self.assertEqual(sorted(previous_irqs), ['30', '31', '32'])
        warnings = [line for line in stderr.splitlines() if 'Unable to move IRQs' in line]
        self.assertEqual(len(warnings), 1)
        self.assertTrue(warnings[0].endswith(': 30,31'), warnings[0])

    def test_irq_masks_are_read_at_runtime_width(self):
        """The mask must come from the file, not the truncated procfs value

        procfs parses /proc/interrupts with one column per online CPU, so a
        mask referencing offline CPUs loses those bits. Callers that save and
        restore the mask use the runtime CPU count, so the 'before' value has
        to be read at that width too.
        """
        ps = mock.MagicMock()
        ps.keys.return_value = []
        # procfs only saw CPUs 0-3 and reports the truncated mask [0]
        irqs = {'40': {'affinity': [0]}}
        seen = []

        def read_irq(filename, nr_cpus):
            if filename == 'default_smp_affinity':
                return list(ALL)
            seen.append((filename, nr_cpus))
            return [3, 8]          # the real mask: CPU 3 plus offline CPU 8

        def set_irq(irq, mask):
            return True

        (_, previous_irqs), _, _ = self.run_isolate(
            ps, irqs, lambda t, c: None, set_irq, read_irq)
        self.assertIn(('40/smp_affinity', NR_CPUS), seen)
        self.assertEqual(previous_irqs['40'], [3, 8])

    def test_vanished_irq_falls_back_to_procfs(self):
        """An IRQ that disappeared since interrupts() was read is skipped"""
        ps = mock.MagicMock()
        ps.keys.return_value = []
        irqs = {'41': {'affinity': [0, 3]}}

        def read_irq(filename, nr_cpus):
            if filename == 'default_smp_affinity':
                return list(ALL)
            raise OSError(errno.ENOENT, 'No such file or directory')

        def set_irq(irq, mask):
            return True

        (_, previous_irqs), _, stderr = self.run_isolate(
            ps, irqs, lambda t, c: None, set_irq, read_irq)
        self.assertEqual(previous_irqs['41'], [0, 3])
        self.assertEqual(stderr, '')

    def test_parse_irq_affinity_filename_raises_on_missing_irq(self):
        """A vanished IRQ must not leave the caller reading an unbound file"""
        real_open = builtins.open

        def fake_open(path, *args, **kwargs):
            if 'smp_affinity' in str(path):
                raise FileNotFoundError(errno.ENOENT, 'No such file')
            return real_open(path, *args, **kwargs)

        with mock.patch('builtins.open', side_effect=fake_open):
            with self.assertRaises(OSError):
                tuna.parse_irq_affinity_filename('9999/smp_affinity', NR_CPUS)


if __name__ == '__main__':
    unittest.main()
