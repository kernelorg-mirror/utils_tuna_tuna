# Tuna Test Suite

This directory contains the test suite for tuna, using Python's `unittest` framework.

## Running Tests

### All Tests

Run all unit tests using any of these methods:

```bash
# Using make (recommended)
make tests
# or
make unit-tests

# Using the test runner directly
./tests/run_tests.sh

# Using Python unittest directly
python3 -m unittest discover -s tests -p "test_*.py" -v
```

### Specific Test File

Run a specific test file:

```bash
# Using make
make test-eperm

# Using Python unittest
python3 -m unittest tests.test_eperm_handling -v
```

### Specific Test Class

Run a specific test class:

```bash
python3 -m unittest tests.test_converters.TestThreadstringToList -v
python3 -m unittest tests.test_converters.TestIrqstringToList -v
```

### Specific Test Method

Run a single test method:

```bash
python3 -m unittest tests.test_eperm_handling.TestEPERMHandling.test_set_affinity_eperm -v
python3 -m unittest tests.test_converters.TestThreadstringToList.test_pattern_with_mock_ps -v
```

## Test Organization

Tests are organized using Python's `unittest` framework. Each test file contains:
- A test class that inherits from `unittest.TestCase`
- Individual test methods (prefixed with `test_`)
- Setup/teardown methods if needed

### Current Tests

- **test_eperm_handling.py** (6 tests) - Tests for EPERM error handling
  - Verifies that Permission Denied errors are handled gracefully
  - Tests reading and setting affinity, scheduler, and priority on PID 1
  - Ensures tuna handles permission errors without crashing

- **test_converters.py** (12 tests) - Tests for argument converter functions
  - Tests `threadstring_to_list()`: Converting thread specifications to PID lists
  - Tests `irqstring_to_list()`: Converting IRQ specifications to IRQ number lists
  - Tests `socketstring_to_list()`: Socket string conversion
  - Uses MockPidStats to test without requiring real process access

### Why Tests Don't Require Root

The tuna program requires root privileges for operations like:
- Setting CPU affinity on other processes
- Changing scheduler policies and priorities
- Moving IRQs to different CPUs
- Isolating CPUs (system-wide CPU management)

However, the tests are designed to run without root privileges:

1. **EPERM tests** verify that permission errors are handled gracefully when running as non-root
   - They intentionally trigger permission errors by trying to modify PID 1
   - Success means the error was caught and handled properly

2. **Converter tests** use mock objects instead of real system access
   - Test pure logic: string parsing and conversion
   - MockPidStats provides test data without accessing /proc
   - No actual process manipulation occurs

**Benefits:**
- Developers can run tests without `sudo`
- Tests run in CI/CD environments without elevated privileges
- Tests are fast and don't affect the running system
- Tests verify both happy path (with mocks) and error path (with real EPERM)

## Writing New Tests

### Test File Structure

Create a new test file following this pattern:

```python
#!/usr/bin/env python3
"""
Description of what this test module tests.
"""

import unittest
import os
import sys


class TestSomething(unittest.TestCase):
    """Test cases for something in tuna"""

    @classmethod
    def setUpClass(cls):
        """Set up test fixtures (runs once before all tests)"""
        # Common setup for all tests in this class
        pass

    def setUp(self):
        """Set up for each test (runs before each test method)"""
        # Per-test setup
        pass

    def test_something(self):
        """Test that something works correctly"""
        # Your test code here
        self.assertEqual(expected, actual)
        self.assertTrue(condition)
        self.assertIn(item, collection)

    def tearDown(self):
        """Clean up after each test (runs after each test method)"""
        # Per-test cleanup
        pass


if __name__ == '__main__':
    unittest.main()
```

### Naming Conventions

- Test files: `test_*.py` (e.g., `test_affinity.py`)
- Test classes: `Test*` (e.g., `TestAffinityFunctions`)
- Test methods: `test_*` (e.g., `test_set_affinity_validates_input`)

### Common Assertions

```python
self.assertEqual(a, b)           # a == b
self.assertNotEqual(a, b)        # a != b
self.assertTrue(x)               # bool(x) is True
self.assertFalse(x)              # bool(x) is False
self.assertIn(a, b)              # a in b
self.assertNotIn(a, b)           # a not in b
self.assertIsNone(x)             # x is None
self.assertIsNotNone(x)          # x is not None
self.assertRaises(Exception, fn) # fn() raises Exception
```

## Requirements

- Python 3.6 or later
- python3-procfs package (for importing procfs module used by converters)
- No other external packages required (uses Python standard library and mocks)

## Expected Output

A successful test run with all 18 tests should look like:

```
Running tuna unit tests...

test_get_affinity_eperm (test_eperm_handling.TestEPERMHandling) ... ok
test_get_priority_eperm (test_eperm_handling.TestEPERMHandling) ... ok
test_get_scheduler_eperm (test_eperm_handling.TestEPERMHandling) ... ok
test_set_affinity_eperm (test_eperm_handling.TestEPERMHandling) ... ok
test_set_priority_eperm (test_eperm_handling.TestEPERMHandling) ... ok
test_set_scheduler_eperm (test_eperm_handling.TestEPERMHandling) ... ok
test_duplicate_irqs_deduplicated (test_converters.TestIrqstringToList) ... ok
test_empty_string (test_converters.TestIrqstringToList) ... ok
test_multiple_numeric_irqs (test_converters.TestIrqstringToList) ... ok
test_single_numeric_irq (test_converters.TestIrqstringToList) ... ok
test_socketstring_exists (test_converters.TestSocketstringToList) ... ok
test_duplicate_pids_deduplicated (test_converters.TestThreadstringToList) ... ok
test_empty_string (test_converters.TestThreadstringToList) ... ok
test_exact_name_with_mock_ps (test_converters.TestThreadstringToList) ... ok
test_mixed_numeric_and_pattern (test_converters.TestThreadstringToList) ... ok
test_multiple_numeric_pids (test_converters.TestThreadstringToList) ... ok
test_pattern_with_mock_ps (test_converters.TestThreadstringToList) ... ok
test_single_numeric_pid (test_converters.TestThreadstringToList) ... ok

----------------------------------------------------------------------
Ran 18 tests in 0.XXXs

OK

All tests passed!
```

## Test Types

Currently all tests are **unit tests** that verify code behavior without requiring:
- Root privileges
- Special system configuration
- External dependencies

Future test categories might include:
- **Integration tests** - Test interaction between tuna components
- **System tests** - Tests requiring actual CPU affinity operations (need root)
- **Regression tests** - Tests for specific bug fixes

## Continuous Integration

The test suite is designed to run in CI/CD environments:
- All tests run without root privileges
- No special system configuration required
- Exit code 0 on success, non-zero on failure
