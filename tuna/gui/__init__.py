# SPDX-License-Identifier: GPL-2.0-only

"""
Copyright (c) 2009 Arnaldo Carvalho de Melo <acme@redhat.com>
Copyright (c) 2015-2026 John Kacur <jkacur@redhat.com>

Application Tuning GUI
"""
__author__ = "Arnaldo Carvalho de Melo <acme@redhat.com>"
__license__ = "GPLv2 License"

DND_TARGET_STRING = 0
DND_TARGET_ROOTWIN = 1

DND_TARGETS = [('STRING', 0, DND_TARGET_STRING),
               ('text/plain', 0, DND_TARGET_STRING),
               ('application/x-rootwin-drop', 0, DND_TARGET_ROOTWIN)]

from .util import *
