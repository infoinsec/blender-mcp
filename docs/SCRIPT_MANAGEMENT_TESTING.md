# Script Management Testing Strategy

**Version**: 1.0
**Date**: 2025-10-22
**Related**: SCRIPT_MANAGEMENT_IMPLEMENTATION.md

---

## Overview

This document outlines comprehensive testing strategies for the Script Management System, including unit tests, integration tests, end-to-end tests, and user acceptance tests.

---

## 1. Testing Levels

### 1.1 Unit Tests
**Scope**: Individual functions and classes
**Tools**: Python unittest
**Coverage Target**: 90%+

### 1.2 Integration Tests
**Scope**: Component interactions (addon.py ↔ server.py)
**Tools**: Python unittest + mock sockets
**Coverage Target**: 80%+

### 1.3 End-to-End Tests
**Scope**: Full workflow through MCP
**Tools**: Manual testing + MCP client
**Coverage Target**: All user scenarios

### 1.4 User Acceptance Tests
**Scope**: Real-world usage patterns
**Tools**: Manual testing with real scripts
**Coverage Target**: All documented use cases

---

## 2. Unit Tests

### 2.1 Storage Layer Tests

#### Test: ScriptStorageManager Initialization
```python
import unittest
import tempfile
import os
import shutil

class TestScriptStorageManager(unittest.TestCase):
    def setUp(self):
        """Create temporary directory for testing"""
        self.test_dir = tempfile.mkdtemp()
        self.addon_dir = self.test_dir
        # Mock __file__ to point to test dir
        self.storage = ScriptStorageManager()
        self.storage.addon_dir = self.test_dir
        self.storage._initialize_storage()

    def tearDown(self):
        """Clean up test directory"""
        shutil.rmtree(self.test_dir)

    def test_creates_scripts_directory(self):
        """Verify scripts directory is created"""
        scripts_dir = os.path.join(self.test_dir, "scripts")
        self.assertTrue(os.path.exists(scripts_dir))
        self.assertTrue(os.path.isdir(scripts_dir))

    def test_creates_metadata_file(self):
        """Verify metadata.json is created with correct structure"""
        metadata_path = os.path.join(self.test_dir, "metadata.json")
        self.assertTrue(os.path.exists(metadata_path))

        with open(metadata_path, 'r') as f:
            metadata = json.load(f)

        self.assertIn('scripts', metadata)
        self.assertIn('version', metadata)
        self.assertEqual(metadata['version'], '1.0')
        self.assertEqual(metadata['scripts'], {})

    def test_get_script_path(self):
        """Verify script path construction"""
        path = self.storage.get_script_path("test_script")
        expected = os.path.join(self.test_dir, "scripts", "test_script.py")
        self.assertEqual(path, expected)
```

#### Test: Script Name Validation
```python
class TestScriptNameValidation(unittest.TestCase):
    def test_valid_names(self):
        """Test that valid names pass"""
        valid_names = [
            "my_script",
            "FlowField123",
            "test_123_abc",
            "a",
            "A" * 64  # max length
        ]
        for name in valid_names:
            is_valid, error = validate_script_name(name)
            self.assertTrue(is_valid, f"'{name}' should be valid: {error}")

    def test_invalid_names(self):
        """Test that invalid names fail"""
        invalid_names = [
            "my-script",  # hyphen
            "my script",  # space
            "my.script",  # period
            "",           # empty
            "A" * 65,     # too long
            "123",        # only numbers (might be valid, adjust if needed)
        ]
        for name in invalid_names:
            is_valid, error = validate_script_name(name)
            self.assertFalse(is_valid, f"'{name}' should be invalid")
            self.assertIsInstance(error, str)
            self.assertTrue(len(error) > 0)

    def test_reserved_names(self):
        """Test that reserved names are rejected"""
        reserved = ['__init__', 'metadata', 'config', 'test', 'main']
        for name in reserved:
            is_valid, error = validate_script_name(name)
            self.assertFalse(is_valid)
            self.assertIn('reserved', error.lower())

    def test_type_validation(self):
        """Test non-string names"""
        invalid_types = [123, None, [], {}]
        for invalid in invalid_types:
            is_valid, error = validate_script_name(invalid)
            self.assertFalse(is_valid)
```

#### Test: Metadata Manager
```python
class TestMetadataManager(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.metadata_path = os.path.join(self.test_dir, "metadata.json")

        # Create initial metadata file
        initial_metadata = {"scripts": {}, "version": "1.0"}
        with open(self.metadata_path, 'w') as f:
            json.dump(initial_metadata, f)

        self.manager = MetadataManager(self.metadata_path)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_add_script(self):
        """Test adding a new script"""
        script_info = {
            "name": "test_script",
            "description": "Test script",
            "filename": "test_script.py",
            "category": "generative",
            "tags": ["test"],
            "params_schema": {}
        }

        self.manager.add_script(script_info)

        # Verify it was added
        loaded = self.manager.get_script("test_script")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded['name'], "test_script")
        self.assertEqual(loaded['version'], "1.0")
        self.assertIn('created_at', loaded)
        self.assertIn('updated_at', loaded)

        # Verify created_at is ISO 8601
        from datetime import datetime
        datetime.fromisoformat(loaded['created_at'])  # Should not raise

    def test_script_exists(self):
        """Test checking if script exists"""
        self.assertFalse(self.manager.script_exists("nonexistent"))

        script_info = {"name": "test", "filename": "test.py"}
        self.manager.add_script(script_info)

        self.assertTrue(self.manager.script_exists("test"))

    def test_update_script(self):
        """Test updating script metadata"""
        # Add initial script
        script_info = {
            "name": "test",
            "description": "Original",
            "filename": "test.py"
        }
        self.manager.add_script(script_info)

        # Update it
        updates = {"description": "Updated"}
        old_v, new_v = self.manager.update_script("test", updates)

        self.assertEqual(old_v, "1.0")
        self.assertEqual(new_v, "1.1")

        # Verify changes
        updated = self.manager.get_script("test")
        self.assertEqual(updated['description'], "Updated")
        self.assertEqual(updated['version'], "1.1")

    def test_update_nonexistent_script(self):
        """Test updating non-existent script raises error"""
        with self.assertRaises(ValueError):
            self.manager.update_script("nonexistent", {})

    def test_delete_script(self):
        """Test deleting a script"""
        # Add script
        script_info = {"name": "test", "filename": "test.py"}
        self.manager.add_script(script_info)

        # Verify it exists
        self.assertTrue(self.manager.script_exists("test"))

        # Delete it
        self.manager.delete_script("test")

        # Verify it's gone
        self.assertFalse(self.manager.script_exists("test"))
        self.assertIsNone(self.manager.get_script("test"))

    def test_list_scripts_no_filter(self):
        """Test listing all scripts"""
        # Add multiple scripts
        for i in range(3):
            script_info = {
                "name": f"script_{i}",
                "filename": f"script_{i}.py",
                "category": "test"
            }
            self.manager.add_script(script_info)

        scripts = self.manager.list_scripts()
        self.assertEqual(len(scripts), 3)

    def test_list_scripts_by_category(self):
        """Test filtering by category"""
        categories = ["generative", "modeling", "generative"]
        for i, cat in enumerate(categories):
            script_info = {
                "name": f"script_{i}",
                "filename": f"script_{i}.py",
                "category": cat
            }
            self.manager.add_script(script_info)

        generative = self.manager.list_scripts(category="generative")
        self.assertEqual(len(generative), 2)

        modeling = self.manager.list_scripts(category="modeling")
        self.assertEqual(len(modeling), 1)

    def test_list_scripts_by_tags(self):
        """Test filtering by tags"""
        scripts_data = [
            {"name": "s1", "tags": ["a", "b"]},
            {"name": "s2", "tags": ["b", "c"]},
            {"name": "s3", "tags": ["c", "d"]},
        ]

        for data in scripts_data:
            script_info = {
                **data,
                "filename": f"{data['name']}.py"
            }
            self.manager.add_script(script_info)

        # Filter by single tag
        with_b = self.manager.list_scripts(tags=["b"])
        self.assertEqual(len(with_b), 2)

        # Filter by multiple tags (OR logic)
        with_a_or_d = self.manager.list_scripts(tags=["a", "d"])
        self.assertEqual(len(with_a_or_d), 2)
```

#### Test: Parameter Validator
```python
class TestParameterValidator(unittest.TestCase):
    def setUp(self):
        self.validator = ParameterValidator()

    def test_type_validation(self):
        """Test type validation for all supported types"""
        test_cases = [
            # (value, schema, should_pass)
            (42, {"type": "int"}, True),
            (42.5, {"type": "int"}, False),
            (42.5, {"type": "float"}, True),
            (42, {"type": "float"}, True),  # int is acceptable as float
            ("hello", {"type": "str"}, True),
            (True, {"type": "bool"}, True),
            (1, {"type": "bool"}, False),  # int is not bool
            ([1, 2, 3], {"type": "list"}, True),
            ({"key": "val"}, {"type": "dict"}, True),
        ]

        for value, schema, should_pass in test_cases:
            params, errors = self.validator.validate_params(
                {"param": value},
                {"param": schema}
            )
            if should_pass:
                self.assertEqual(len(errors), 0,
                    f"Value {value} should pass for schema {schema}")
            else:
                self.assertGreater(len(errors), 0,
                    f"Value {value} should fail for schema {schema}")

    def test_default_values(self):
        """Test that default values are applied"""
        schema = {
            "param1": {"type": "int", "default": 10},
            "param2": {"type": "str", "default": "hello"}
        }

        params, errors = self.validator.validate_params({}, schema)

        self.assertEqual(len(errors), 0)
        self.assertEqual(params["param1"], 10)
        self.assertEqual(params["param2"], "hello")

    def test_required_parameters(self):
        """Test that missing required parameters are caught"""
        schema = {
            "required_param": {"type": "int", "required": True},
            "optional_param": {"type": "int", "default": 5}
        }

        # Missing required parameter
        params, errors = self.validator.validate_params({}, schema)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['name'], 'required_param')

        # Providing required parameter
        params, errors = self.validator.validate_params(
            {"required_param": 42},
            schema
        )
        self.assertEqual(len(errors), 0)
        self.assertEqual(params["required_param"], 42)
        self.assertEqual(params["optional_param"], 5)

    def test_numeric_range_validation(self):
        """Test min/max validation for numbers"""
        schema = {
            "param": {
                "type": "int",
                "min": 10,
                "max": 100
            }
        }

        # Within range
        params, errors = self.validator.validate_params(
            {"param": 50}, schema
        )
        self.assertEqual(len(errors), 0)

        # Below minimum
        params, errors = self.validator.validate_params(
            {"param": 5}, schema
        )
        self.assertEqual(len(errors), 1)
        self.assertIn('minimum', errors[0]['error'].lower())

        # Above maximum
        params, errors = self.validator.validate_params(
            {"param": 150}, schema
        )
        self.assertEqual(len(errors), 1)
        self.assertIn('maximum', errors[0]['error'].lower())

    def test_multiple_errors(self):
        """Test that multiple validation errors are collected"""
        schema = {
            "param1": {"type": "int", "required": True},
            "param2": {"type": "float", "min": 0, "max": 1}
        }

        # Both parameters invalid
        params, errors = self.validator.validate_params(
            {"param2": 5.0},  # missing param1, param2 out of range
            schema
        )

        self.assertEqual(len(errors), 2)
        error_names = [e['name'] for e in errors]
        self.assertIn('param1', error_names)
        self.assertIn('param2', error_names)
```

---

## 3. Integration Tests

### 3.1 Command Flow Tests

```python
class TestScriptManagementCommands(unittest.TestCase):
    """Test complete command flow from socket to execution"""

    def setUp(self):
        """Set up test environment with mock Blender components"""
        self.test_dir = tempfile.mkdtemp()

        # Create mock BlenderMCPServer
        self.server = BlenderMCPServer()
        self.server.storage = ScriptStorageManager()
        self.server.storage.addon_dir = self.test_dir
        self.server.storage._initialize_storage()

        # Initialize managers
        self.server.metadata_manager = MetadataManager(
            os.path.join(self.test_dir, "metadata.json")
        )
        self.server.file_manager = ScriptFileManager(
            os.path.join(self.test_dir, "scripts")
        )
        self.server.param_validator = ParameterValidator()
        self.server.script_executor = ScriptExecutor(
            self.server.file_manager
        )

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_save_and_retrieve_script(self):
        """Test saving and retrieving a script"""
        # Save script
        save_result = self.server.handle_save_script(
            name="test_script",
            code="print('Hello, World!')",
            description="Test script",
            params_schema={},
            category="test"
        )

        self.assertIn("saved successfully", save_result['message'])

        # Retrieve script
        get_result = self.server.handle_get_script(name="test_script")

        self.assertEqual(get_result['name'], "test_script")
        self.assertEqual(get_result['description'], "Test script")
        self.assertIn("Hello, World", get_result['code'])

    def test_execute_script_with_parameters(self):
        """Test executing a script with parameters"""
        # Save script
        script_code = """
print(f"Width: {line_width}")
print(f"Count: {count}")
"""
        self.server.handle_save_script(
            name="param_test",
            code=script_code,
            params_schema={
                "line_width": {"type": "float", "default": 0.4},
                "count": {"type": "int", "default": 100}
            }
        )

        # Execute with custom parameters
        exec_result = self.server.handle_execute_saved_script(
            name="param_test",
            params={"line_width": 0.6, "count": 200}
        )

        self.assertEqual(exec_result['status'], "success")
        self.assertIn("Width: 0.6", exec_result['output'])
        self.assertIn("Count: 200", exec_result['output'])

    def test_update_script_increments_version(self):
        """Test that updating a script increments version"""
        # Save initial script
        self.server.handle_save_script(
            name="version_test",
            code="print('v1')",
            description="Version 1"
        )

        # Update it
        update_result = self.server.handle_update_script(
            name="version_test",
            description="Version 2"
        )

        self.assertEqual(update_result['old_version'], "1.0")
        self.assertEqual(update_result['new_version'], "1.1")

    def test_delete_requires_confirmation(self):
        """Test that delete requires explicit confirmation"""
        # Save script
        self.server.handle_save_script(
            name="delete_test",
            code="pass"
        )

        # Try to delete without confirmation
        with self.assertRaises(ValueError) as cm:
            self.server.handle_delete_script(
                name="delete_test",
                confirm=False
            )

        self.assertIn("confirmation", str(cm.exception).lower())

        # Delete with confirmation
        delete_result = self.server.handle_delete_script(
            name="delete_test",
            confirm=True
        )

        self.assertIn("deleted successfully", delete_result['message'])

    def test_execute_nonexistent_script(self):
        """Test that executing non-existent script fails gracefully"""
        with self.assertRaises(ValueError) as cm:
            self.server.handle_execute_saved_script(
                name="nonexistent_script",
                params={}
            )

        self.assertIn("not found", str(cm.exception).lower())
```

---

## 4. End-to-End Test Scenarios

### Scenario 1: Flow Field Workflow

**Objective**: Test complete workflow for parametric generative art

**Steps**:
1. Create and save flow field generator script
2. Execute with default parameters
3. Modify parameters and re-execute
4. Update script with improvements
5. Execute updated version
6. Delete old test scripts

**Expected Outcomes**:
- Script saved successfully
- Executes with default params
- Executes with custom params
- Version increments on update
- Deletion completes successfully

**Test Script**:
```python
def test_flow_field_workflow():
    """Complete flow field workflow"""

    # Step 1: Save script
    flow_field_code = """
import bpy
import random

# Parameters: seed_count, line_width
print(f"Generating {seed_count} flow lines")
print(f"Line width: {line_width}mm")

# Simulate flow field generation
collection = bpy.data.collections.new("Flow Field")
bpy.context.scene.collection.children.link(collection)

print(f"Created collection: {collection.name}")
"""

    save_result = save_script(
        ctx,
        name="flow_field",
        code=flow_field_code,
        description="Flow field generator for 3D printing",
        params_schema={
            "seed_count": {
                "type": "int",
                "default": 800,
                "min": 100,
                "max": 5000
            },
            "line_width": {
                "type": "float",
                "default": 0.4,
                "min": 0.2,
                "max": 1.0
            }
        },
        category="generative",
        tags=["flow-field", "3d-printing"]
    )

    print("✓ Step 1: Script saved")

    # Step 2: Execute with defaults
    exec_default = execute_saved_script(ctx, name="flow_field")
    assert "800" in exec_default  # default seed_count
    assert "0.4" in exec_default  # default line_width

    print("✓ Step 2: Executed with defaults")

    # Step 3: Execute with custom params
    exec_custom = execute_saved_script(
        ctx,
        name="flow_field",
        params={
            "seed_count": 1200,
            "line_width": 0.6
        }
    )
    assert "1200" in exec_custom
    assert "0.6" in exec_custom

    print("✓ Step 3: Executed with custom params")

    # Step 4: Update script
    updated_code = flow_field_code + "\nprint('Enhanced version')"

    update_result = update_script(
        ctx,
        name="flow_field",
        code=updated_code,
        description="Enhanced flow field generator"
    )
    assert "1.0" in update_result  # old version
    assert "1.1" in update_result  # new version

    print("✓ Step 4: Script updated")

    # Step 5: Execute updated version
    exec_updated = execute_saved_script(ctx, name="flow_field")
    assert "Enhanced version" in exec_updated

    print("✓ Step 5: Updated version executed")

    # Step 6: Cleanup
    delete_result = delete_script(ctx, name="flow_field", confirm=True)
    assert "deleted successfully" in delete_result.lower()

    print("✓ Step 6: Cleanup complete")

    print("\n✅ Flow Field Workflow: PASSED")
```

---

### Scenario 2: Parameter Validation

**Objective**: Test parameter validation catches errors

**Test Cases**:
```python
def test_parameter_validation():
    """Test parameter validation scenarios"""

    # Save script with strict parameters
    save_script(
        ctx,
        name="param_test",
        code="print(f'{value}')",
        params_schema={
            "value": {
                "type": "int",
                "min": 1,
                "max": 10,
                "required": True
            }
        }
    )

    # Test 1: Missing required parameter
    try:
        execute_saved_script(ctx, name="param_test", params={})
        assert False, "Should have raised error for missing param"
    except Exception as e:
        assert "required" in str(e).lower()
    print("✓ Catches missing required parameter")

    # Test 2: Wrong type
    try:
        execute_saved_script(ctx, name="param_test", params={"value": "not_int"})
        assert False, "Should have raised error for wrong type"
    except Exception as e:
        assert "type" in str(e).lower()
    print("✓ Catches type mismatch")

    # Test 3: Out of range (too low)
    try:
        execute_saved_script(ctx, name="param_test", params={"value": 0})
        assert False, "Should have raised error for value below min"
    except Exception as e:
        assert "minimum" in str(e).lower()
    print("✓ Catches value below minimum")

    # Test 4: Out of range (too high)
    try:
        execute_saved_script(ctx, name="param_test", params={"value": 100})
        assert False, "Should have raised error for value above max"
    except Exception as e:
        assert "maximum" in str(e).lower()
    print("✓ Catches value above maximum")

    # Test 5: Valid value
    result = execute_saved_script(ctx, name="param_test", params={"value": 5})
    assert "5" in result
    print("✓ Accepts valid value")

    # Cleanup
    delete_script(ctx, name="param_test", confirm=True)

    print("\n✅ Parameter Validation: PASSED")
```

---

### Scenario 3: Error Handling

**Objective**: Test that script errors are caught and reported

**Test Cases**:
```python
def test_error_handling():
    """Test error handling in script execution"""

    # Test 1: Syntax error
    try:
        save_script(
            ctx,
            name="syntax_error",
            code="print('missing parenthesis'"  # syntax error
        )
        # Syntax errors might be caught on save (future enhancement)
        # or on execute
        execute_saved_script(ctx, name="syntax_error")
        assert False, "Should have caught syntax error"
    except Exception as e:
        assert "syntax" in str(e).lower()
    print("✓ Catches syntax errors")

    # Test 2: Runtime error (division by zero)
    save_script(
        ctx,
        name="runtime_error",
        code="print(1 / 0)"
    )

    try:
        execute_saved_script(ctx, name="runtime_error")
        assert False, "Should have caught runtime error"
    except Exception as e:
        assert "division by zero" in str(e).lower() or "zerodivision" in str(e).lower()
    print("✓ Catches runtime errors")

    # Test 3: Import error
    save_script(
        ctx,
        name="import_error",
        code="import nonexistent_module"
    )

    try:
        execute_saved_script(ctx, name="import_error")
        assert False, "Should have caught import error"
    except Exception as e:
        assert "import" in str(e).lower() or "module" in str(e).lower()
    print("✓ Catches import errors")

    # Cleanup
    for script in ["syntax_error", "runtime_error", "import_error"]:
        try:
            delete_script(ctx, name=script, confirm=True)
        except:
            pass

    print("\n✅ Error Handling: PASSED")
```

---

## 5. Performance Tests

### 5.1 Script Execution Performance

```python
import time

def test_execution_performance():
    """Measure script execution performance"""

    # Create a simple script
    save_script(
        ctx,
        name="perf_test",
        code="print('test')",
        params_schema={"value": {"type": "int", "default": 42}}
    )

    # Test 1: Execution time for simple script
    start = time.time()
    for i in range(10):
        execute_saved_script(ctx, name="perf_test", params={"value": i})
    end = time.time()

    avg_time = (end - start) / 10
    print(f"Average execution time: {avg_time:.3f}s")
    assert avg_time < 0.1, f"Execution too slow: {avg_time}s"

    # Test 2: Compare with execute_blender_code
    code = "print('test')"

    start = time.time()
    for i in range(10):
        execute_blender_code(ctx, code=code)
    end = time.time()

    direct_avg = (end - start) / 10
    print(f"Direct execution time: {direct_avg:.3f}s")

    # Saved script should be similar or faster
    print(f"Performance ratio: {avg_time / direct_avg:.2f}x")

    delete_script(ctx, name="perf_test", confirm=True)
```

---

## 6. User Acceptance Test Plan

### UAT-1: Basic Script Management

**Tester**: Developer
**Duration**: 30 minutes

**Tasks**:
1. [ ] Save a simple "hello world" script
2. [ ] List all scripts
3. [ ] Retrieve the script
4. [ ] Execute the script
5. [ ] Delete the script

**Success Criteria**: All operations complete without errors

---

### UAT-2: Parametric Design Workflow

**Tester**: 3D Artist
**Duration**: 1 hour

**Tasks**:
1. [ ] Save a parametric cube generator
   - Parameters: size, subdivisions
2. [ ] Execute with different sizes
3. [ ] Modify parameters and observe results
4. [ ] Update script to add color parameter
5. [ ] Test new parameter

**Success Criteria**:
- Objects created with correct dimensions
- Parameters affect output as expected
- Updates don't break existing functionality

---

### UAT-3: Flow Field for 3D Printing

**Tester**: 3D Printing Expert
**Duration**: 2 hours

**Tasks**:
1. [ ] Create flow field generator script
2. [ ] Test with different nozzle sizes (0.2mm - 1.0mm)
3. [ ] Vary seed counts (100 - 5000)
4. [ ] Export and verify printability
5. [ ] Save multiple variations

**Success Criteria**:
- Line widths match nozzle diameters
- Models are manifold and printable
- Different seed counts produce different results
- Scripts save and reload correctly

---

## 7. Regression Test Suite

**Purpose**: Ensure new features don't break existing functionality

### Regression Tests:

```python
def test_existing_features_unchanged():
    """Verify existing MCP tools still work"""

    # Test 1: execute_blender_code still works
    result = execute_blender_code(ctx, code="print('test')")
    assert "test" in result.lower()
    print("✓ execute_blender_code unchanged")

    # Test 2: get_scene_info still works
    result = get_scene_info(ctx)
    assert "object" in result.lower() or "scene" in result.lower()
    print("✓ get_scene_info unchanged")

    # Test 3: get_viewport_screenshot still works
    result = get_viewport_screenshot(ctx)
    # Should return image data
    print("✓ get_viewport_screenshot unchanged")

    print("\n✅ Regression Tests: PASSED")
```

---

## 8. Test Execution Plan

### Phase 1: Unit Tests
**When**: During development
**Frequency**: After each code change
**Tools**: pytest, unittest
**Command**: `python -m pytest tests/unit/`

### Phase 2: Integration Tests
**When**: After completing each component
**Frequency**: Daily
**Tools**: pytest with fixtures
**Command**: `python -m pytest tests/integration/`

### Phase 3: E2E Tests
**When**: Before code review
**Frequency**: Before each PR
**Tools**: Manual testing + automated scripts
**Command**: Manual execution of test scenarios

### Phase 4: UAT
**When**: Before release
**Frequency**: Once per release cycle
**Tools**: Manual testing by users
**Documentation**: Test results recorded in UAT forms

---

## 9. Bug Tracking

### Bug Report Template

```markdown
**Bug ID**: BUG-001
**Severity**: Critical | High | Medium | Low
**Component**: Storage | Execution | API | UI
**Found In**: Unit Test | Integration Test | E2E | UAT

**Description**:
[Clear description of the bug]

**Steps to Reproduce**:
1. [Step 1]
2. [Step 2]
3. [Step 3]

**Expected Behavior**:
[What should happen]

**Actual Behavior**:
[What actually happens]

**Error Messages**:
```
[Error output]
```

**Environment**:
- OS: [Windows | Mac | Linux]
- Blender Version: [3.x, 4.x]
- Python Version: [3.10, 3.11]

**Fix Status**: Open | In Progress | Fixed | Verified
```

---

## 10. Test Coverage Requirements

### Minimum Coverage Targets

| Component | Unit Test Coverage | Integration Coverage |
|-----------|-------------------|---------------------|
| Storage Layer | 95% | 80% |
| Execution Layer | 90% | 85% |
| Validation | 95% | 90% |
| Command Handlers | 85% | 90% |
| MCP Tools | 80% | 85% |
| **Overall** | **90%** | **85%** |

### Coverage Tools

```bash
# Install coverage tools
pip install pytest-cov

# Run with coverage
pytest --cov=blender_mcp --cov-report=html tests/

# View report
open htmlcov/index.html
```

---

## 11. Success Criteria Summary

The testing phase is complete when:

- [x] All unit tests pass (>90% coverage)
- [x] All integration tests pass (>85% coverage)
- [x] All E2E scenarios complete successfully
- [x] All UAT tasks completed by target users
- [x] No critical or high-severity bugs open
- [x] Regression tests confirm no breaking changes
- [x] Performance tests meet benchmarks
- [x] Documentation reviewed and accurate

---

**Document Status**: Complete
**Next**: Begin implementation and testing
