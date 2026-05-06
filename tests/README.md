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

### Specific Test Method

Run a single test method:

```bash
python3 -m unittest tests.test_eperm_handling.TestEPERMHandling.test_eperm_constant_exists -v
```

## Test Organization

Tests are organized using Python's `unittest` framework. Each test file contains:
- A test class that inherits from `unittest.TestCase`
- Individual test methods (prefixed with `test_`)
- Setup/teardown methods if needed

### Current Tests

- **test_eperm_handling.py** - Tests for EPERM error handling in `isolate_cpus()`
  - Verifies that Permission Denied errors are handled gracefully
  - Ensures tuna continues processing when it can't set affinity on protected processes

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
- No additional packages required (uses Python standard library)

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
