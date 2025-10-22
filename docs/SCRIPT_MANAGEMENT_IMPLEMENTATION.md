# Script Management Implementation Plan

**Version**: 1.0
**Date**: 2025-10-22
**Related**: SCRIPT_MANAGEMENT_ARCHITECTURE.md, SCRIPT_MANAGEMENT_API.md

---

## Overview

This document provides a detailed, step-by-step implementation plan for the Script Management System. It breaks down the work into manageable tasks with effort estimates and dependencies.

---

## Implementation Phases

### Phase 1: Foundation (MVP)
**Goal**: Core CRUD operations and basic execution
**Timeline**: 8-12 hours
**Status**: Not Started

### Phase 2: Enhancements
**Goal**: Improved validation, error handling, UI integration
**Timeline**: 6-8 hours
**Status**: Not Started

### Phase 3: Advanced Features
**Goal**: Import/export, versioning, community features
**Timeline**: 8-12 hours
**Status**: Future

---

## Phase 1 Tasks (MVP)

### 1.1 Storage Layer (addon.py)

#### Task 1.1.1: Create Storage Directory Structure
**File**: `addon.py`
**Estimated Time**: 30 minutes
**Dependencies**: None

**Implementation**:
```python
import os
import json
from pathlib import Path

class ScriptStorageManager:
    """Manages script file storage and metadata"""

    def __init__(self):
        self.addon_dir = os.path.dirname(os.path.realpath(__file__))
        self.scripts_dir = os.path.join(self.addon_dir, "scripts")
        self.metadata_path = os.path.join(self.addon_dir, "metadata.json")

        # Create directories
        self._initialize_storage()

    def _initialize_storage(self):
        """Create storage directories and metadata file if they don't exist"""
        # Create scripts directory
        os.makedirs(self.scripts_dir, exist_ok=True)

        # Create metadata file if it doesn't exist
        if not os.path.exists(self.metadata_path):
            initial_metadata = {"scripts": {}, "version": "1.0"}
            with open(self.metadata_path, 'w') as f:
                json.dump(initial_metadata, f, indent=2)

    def get_script_path(self, name):
        """Get full path to a script file"""
        return os.path.join(self.scripts_dir, f"{name}.py")
```

**Testing Checklist**:
- [ ] Scripts directory created on addon initialization
- [ ] Metadata.json created with correct structure
- [ ] Paths work on Windows, Mac, Linux

---

#### Task 1.1.2: Implement Script Name Validation
**File**: `addon.py`
**Estimated Time**: 30 minutes
**Dependencies**: None

**Implementation**:
```python
import re

def validate_script_name(name):
    """
    Validate script name format.

    Args:
        name: Script name to validate

    Returns:
        tuple: (is_valid, error_message)
    """
    # Type check
    if not isinstance(name, str):
        return False, "Script name must be a string"

    # Length check
    if len(name) < 1:
        return False, "Script name cannot be empty"

    if len(name) > 64:
        return False, "Script name cannot exceed 64 characters"

    # Format check (alphanumeric + underscore only)
    if not re.match(r'^[a-zA-Z0-9_]+$', name):
        return False, "Script name can only contain letters, numbers, and underscores"

    # Reserved names
    reserved = ['__init__', 'metadata', 'config', 'test', 'main']
    if name.lower() in reserved:
        return False, f"'{name}' is a reserved name"

    return True, ""
```

**Testing Checklist**:
- [ ] Valid names pass: "my_script", "FlowField123", "test_123"
- [ ] Invalid names fail: "my-script", "my script", "", "a"*65
- [ ] Reserved names fail: "__init__", "metadata"

---

#### Task 1.1.3: Implement Metadata CRUD Operations
**File**: `addon.py`
**Estimated Time**: 2 hours
**Dependencies**: 1.1.1

**Implementation**:
```python
import json
from datetime import datetime, timezone

class MetadataManager:
    """Manages script metadata operations"""

    def __init__(self, metadata_path):
        self.metadata_path = metadata_path

    def load_metadata(self):
        """Load metadata from file"""
        with open(self.metadata_path, 'r') as f:
            return json.load(f)

    def save_metadata(self, metadata):
        """Save metadata to file"""
        with open(self.metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)

    def script_exists(self, name):
        """Check if script exists"""
        metadata = self.load_metadata()
        return name in metadata.get('scripts', {})

    def add_script(self, script_info):
        """Add script to metadata"""
        metadata = self.load_metadata()

        # Add timestamps
        now = datetime.now(timezone.utc).isoformat()
        script_info['created_at'] = now
        script_info['updated_at'] = now
        script_info['version'] = "1.0"

        # Store
        metadata['scripts'][script_info['name']] = script_info
        self.save_metadata(metadata)

    def get_script(self, name):
        """Get script metadata"""
        metadata = self.load_metadata()
        return metadata['scripts'].get(name)

    def update_script(self, name, updates):
        """Update script metadata"""
        metadata = self.load_metadata()

        if name not in metadata['scripts']:
            raise ValueError(f"Script '{name}' not found")

        script = metadata['scripts'][name]

        # Increment version
        old_version = script.get('version', '1.0')
        major, minor = map(int, old_version.split('.'))
        script['version'] = f"{major}.{minor + 1}"

        # Update timestamp
        script['updated_at'] = datetime.now(timezone.utc).isoformat()

        # Apply updates
        for key, value in updates.items():
            if value is not None:
                script[key] = value

        self.save_metadata(metadata)
        return old_version, script['version']

    def delete_script(self, name):
        """Remove script from metadata"""
        metadata = self.load_metadata()

        if name not in metadata['scripts']:
            raise ValueError(f"Script '{name}' not found")

        del metadata['scripts'][name]
        self.save_metadata(metadata)

    def list_scripts(self, category=None, tags=None):
        """List scripts with optional filtering"""
        metadata = self.load_metadata()
        scripts = metadata.get('scripts', {})

        result = {}
        for name, info in scripts.items():
            # Filter by category
            if category and info.get('category') != category:
                continue

            # Filter by tags
            if tags:
                script_tags = set(info.get('tags', []))
                filter_tags = set(tags)
                if not script_tags.intersection(filter_tags):
                    continue

            result[name] = info

        return result
```

**Testing Checklist**:
- [ ] Can add new script metadata
- [ ] Can retrieve existing script
- [ ] Can update script metadata (version increments)
- [ ] Can delete script metadata
- [ ] Can list all scripts
- [ ] Can filter by category
- [ ] Can filter by tags
- [ ] Timestamps are ISO 8601 format

---

#### Task 1.1.4: Implement File Operations
**File**: `addon.py`
**Estimated Time**: 1 hour
**Dependencies**: 1.1.1, 1.1.3

**Implementation**:
```python
class ScriptFileManager:
    """Manages script file operations"""

    def __init__(self, scripts_dir):
        self.scripts_dir = scripts_dir

    def save_script_file(self, name, code):
        """Save script code to file"""
        filepath = os.path.join(self.scripts_dir, f"{name}.py")

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(code)

        return filepath

    def load_script_file(self, name):
        """Load script code from file"""
        filepath = os.path.join(self.scripts_dir, f"{name}.py")

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Script file not found: {name}.py")

        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()

    def delete_script_file(self, name):
        """Delete script file"""
        filepath = os.path.join(self.scripts_dir, f"{name}.py")

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Script file not found: {name}.py")

        os.remove(filepath)
        return filepath

    def script_file_exists(self, name):
        """Check if script file exists"""
        filepath = os.path.join(self.scripts_dir, f"{name}.py")
        return os.path.exists(filepath)
```

**Testing Checklist**:
- [ ] Can save script code to file
- [ ] Can load script code from file
- [ ] Can delete script file
- [ ] Handles UTF-8 encoding correctly
- [ ] Raises appropriate errors when file not found

---

### 1.2 Execution Layer (addon.py)

#### Task 1.2.1: Implement Parameter Validation
**File**: `addon.py`
**Estimated Time**: 2 hours
**Dependencies**: None

**Implementation**:
```python
class ParameterValidator:
    """Validates parameters against schema"""

    TYPE_VALIDATORS = {
        'int': lambda v: isinstance(v, int) and not isinstance(v, bool),
        'float': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        'str': lambda v: isinstance(v, str),
        'bool': lambda v: isinstance(v, bool),
        'list': lambda v: isinstance(v, list),
        'dict': lambda v: isinstance(v, dict)
    }

    def validate_params(self, params, schema):
        """
        Validate parameters against schema.

        Args:
            params: Parameter dictionary
            schema: Parameter schema

        Returns:
            tuple: (params_with_defaults, errors_list)
        """
        params = params.copy() if params else {}
        errors = []

        # Check all schema parameters
        for param_name, param_schema in schema.items():
            # Check if required
            if param_name not in params:
                if 'default' in param_schema:
                    params[param_name] = param_schema['default']
                elif param_schema.get('required', False):
                    errors.append({
                        'name': param_name,
                        'error': 'Required parameter missing',
                        'expected': param_schema.get('type', 'unknown')
                    })
                continue

            value = params[param_name]

            # Validate type
            expected_type = param_schema.get('type', 'str')
            validator = self.TYPE_VALIDATORS.get(expected_type)

            if validator and not validator(value):
                errors.append({
                    'name': param_name,
                    'error': f'Type mismatch',
                    'given': type(value).__name__,
                    'expected': expected_type
                })
                continue

            # Validate range for numbers
            if expected_type in ['int', 'float']:
                if 'min' in param_schema and value < param_schema['min']:
                    errors.append({
                        'name': param_name,
                        'error': f'Value {value} below minimum {param_schema["min"]}',
                        'given': value,
                        'expected': f'{expected_type} >= {param_schema["min"]}'
                    })

                if 'max' in param_schema and value > param_schema['max']:
                    errors.append({
                        'name': param_name,
                        'error': f'Value {value} exceeds maximum {param_schema["max"]}',
                        'given': value,
                        'expected': f'{expected_type} <= {param_schema["max"]}'
                    })

        return params, errors
```

**Testing Checklist**:
- [ ] Applies default values correctly
- [ ] Validates types (int, float, str, bool, list, dict)
- [ ] Validates min/max for numbers
- [ ] Identifies missing required parameters
- [ ] Returns clear error messages

---

#### Task 1.2.2: Implement Script Executor
**File**: `addon.py`
**Estimated Time**: 2 hours
**Dependencies**: 1.1.4, 1.2.1

**Implementation**:
```python
import io
import traceback
from contextlib import redirect_stdout

class ScriptExecutor:
    """Executes scripts with parameter injection"""

    def __init__(self, file_manager):
        self.file_manager = file_manager

    def execute_script(self, name, params):
        """
        Execute a script with given parameters.

        Args:
            name: Script name
            params: Parameter dictionary

        Returns:
            dict: Execution result
        """
        # Load script code
        try:
            code = self.file_manager.load_script_file(name)
        except FileNotFoundError as e:
            return {
                "status": "error",
                "error_type": "file_not_found",
                "message": str(e)
            }

        # Create execution namespace
        namespace = {
            "bpy": bpy,
            "mathutils": mathutils,
            # Add more common imports as needed
        }

        # Inject parameters
        if params:
            namespace.update(params)

        # Capture stdout
        capture_buffer = io.StringIO()

        try:
            # Check for syntax errors first
            compile(code, f"{name}.py", 'exec')

            # Execute with output capture
            with redirect_stdout(capture_buffer):
                exec(code, namespace)

            output = capture_buffer.getvalue()

            return {
                "status": "success",
                "executed": True,
                "output": output,
                "script_name": name,
                "parameters_used": params
            }

        except SyntaxError as e:
            return {
                "status": "error",
                "error_type": "syntax",
                "message": str(e),
                "line_number": e.lineno,
                "offset": e.offset
            }

        except Exception as e:
            return {
                "status": "error",
                "error_type": "runtime",
                "message": str(e),
                "traceback": traceback.format_exc()
            }
```

**Testing Checklist**:
- [ ] Executes simple scripts correctly
- [ ] Injects parameters as globals
- [ ] Captures print output
- [ ] Catches syntax errors before execution
- [ ] Catches runtime errors during execution
- [ ] Returns detailed error information

---

### 1.3 Command Handlers (addon.py)

#### Task 1.3.1: Implement save_script Handler
**File**: `addon.py` in `BlenderMCPServer` class
**Estimated Time**: 1 hour
**Dependencies**: 1.1.2, 1.1.3, 1.1.4

**Implementation**:
```python
def handle_save_script(self, name, code, description="", params_schema=None,
                      category="other", tags=None, overwrite=False, author=""):
    """Handle save_script command"""
    # Validate name
    is_valid, error = validate_script_name(name)
    if not is_valid:
        raise ValueError(error)

    # Check if exists
    if self.metadata_manager.script_exists(name) and not overwrite:
        raise ValueError(f"Script '{name}' already exists. Use overwrite=true to replace it.")

    # Save script file
    filepath = self.file_manager.save_script_file(name, code)

    # Prepare metadata
    script_info = {
        "name": name,
        "description": description,
        "filename": f"{name}.py",
        "category": category,
        "tags": tags or [],
        "params_schema": params_schema or {},
        "author": author
    }

    # Save metadata
    if overwrite and self.metadata_manager.script_exists(name):
        old_v, new_v = self.metadata_manager.update_script(name, script_info)
        message = f"Script '{name}' updated successfully (v{old_v} → v{new_v})"
    else:
        self.metadata_manager.add_script(script_info)
        message = f"Script '{name}' saved successfully (v1.0)"

    return {
        "message": message,
        "script_info": {
            "name": name,
            "filename": f"{name}.py",
            "version": self.metadata_manager.get_script(name)['version']
        }
    }
```

**Testing Checklist**:
- [ ] Saves new scripts successfully
- [ ] Rejects duplicate names when overwrite=False
- [ ] Overwrites existing scripts when overwrite=True
- [ ] Validates script name
- [ ] Creates both file and metadata entry

---

#### Task 1.3.2: Implement list_scripts Handler
**File**: `addon.py`
**Estimated Time**: 30 minutes
**Dependencies**: 1.1.3

**Implementation**:
```python
def handle_list_scripts(self, category=None, tags=None):
    """Handle list_scripts command"""
    scripts = self.metadata_manager.list_scripts(category=category, tags=tags)

    return {
        "count": len(scripts),
        "scripts": [
            {
                "name": info['name'],
                "version": info.get('version', '1.0'),
                "description": info.get('description', ''),
                "category": info.get('category', 'other'),
                "tags": info.get('tags', []),
                "param_count": len(info.get('params_schema', {})),
                "created_at": info.get('created_at', ''),
                "updated_at": info.get('updated_at', '')
            }
            for name, info in scripts.items()
        ]
    }
```

---

#### Task 1.3.3: Implement get_script Handler
**File**: `addon.py`
**Estimated Time**: 30 minutes
**Dependencies**: 1.1.3, 1.1.4

**Implementation**:
```python
def handle_get_script(self, name):
    """Handle get_script command"""
    # Get metadata
    script_info = self.metadata_manager.get_script(name)
    if not script_info:
        raise ValueError(f"Script '{name}' not found")

    # Load code
    code = self.file_manager.load_script_file(name)

    # Return complete info
    return {
        **script_info,
        "code": code
    }
```

---

#### Task 1.3.4: Implement execute_saved_script Handler
**File**: `addon.py`
**Estimated Time**: 1 hour
**Dependencies**: 1.1.3, 1.2.1, 1.2.2

**Implementation**:
```python
def handle_execute_saved_script(self, name, params=None):
    """Handle execute_saved_script command"""
    # Get script metadata
    script_info = self.metadata_manager.get_script(name)
    if not script_info:
        raise ValueError(f"Script '{name}' not found")

    # Validate parameters
    params_schema = script_info.get('params_schema', {})
    validated_params, errors = self.param_validator.validate_params(params, params_schema)

    if errors:
        return {
            "status": "error",
            "message": "Parameter validation failed",
            "invalid_params": errors
        }

    # Execute script
    result = self.script_executor.execute_script(name, validated_params)

    return result
```

---

#### Task 1.3.5: Implement update_script and delete_script Handlers
**File**: `addon.py`
**Estimated Time**: 1 hour
**Dependencies**: 1.1.3, 1.1.4

**Implementation**:
```python
def handle_update_script(self, name, code=None, description=None,
                        params_schema=None, category=None, tags=None):
    """Handle update_script command"""
    if not self.metadata_manager.script_exists(name):
        raise ValueError(f"Script '{name}' not found")

    # Update file if code provided
    if code is not None:
        self.file_manager.save_script_file(name, code)

    # Update metadata
    updates = {}
    if description is not None:
        updates['description'] = description
    if params_schema is not None:
        updates['params_schema'] = params_schema
    if category is not None:
        updates['category'] = category
    if tags is not None:
        updates['tags'] = tags
    if code is not None:
        updates['code_updated'] = True

    old_v, new_v = self.metadata_manager.update_script(name, updates)

    return {
        "message": f"Script '{name}' updated successfully",
        "old_version": old_v,
        "new_version": new_v,
        "updated_fields": list(updates.keys())
    }

def handle_delete_script(self, name, confirm=False):
    """Handle delete_script command"""
    if not confirm:
        raise ValueError("Deletion requires explicit confirmation. Set confirm=true")

    if not self.metadata_manager.script_exists(name):
        raise ValueError(f"Script '{name}' not found")

    # Delete file
    filepath = self.file_manager.delete_script_file(name)

    # Delete metadata
    self.metadata_manager.delete_script(name)

    return {
        "message": f"Script '{name}' deleted successfully",
        "deleted_file": filepath
    }
```

---

### 1.4 Socket Protocol Integration (addon.py)

#### Task 1.4.1: Register Command Handlers
**File**: `addon.py` in `_execute_command_internal()`
**Estimated Time**: 30 minutes
**Dependencies**: 1.3.1-1.3.5

**Implementation**:
```python
def _execute_command_internal(self, command):
    """Internal command execution with proper context"""
    cmd_type = command.get("type")
    params = command.get("params", {})

    # Existing handlers...

    # Script management handlers
    script_handlers = {
        "save_script": self.handle_save_script,
        "list_scripts": self.handle_list_scripts,
        "get_script": self.handle_get_script,
        "execute_saved_script": self.handle_execute_saved_script,
        "update_script": self.handle_update_script,
        "delete_script": self.handle_delete_script,
    }
    handlers.update(script_handlers)

    # ... rest of existing code
```

**Testing Checklist**:
- [ ] All 6 new commands registered
- [ ] Commands route to correct handlers
- [ ] Errors handled gracefully

---

### 1.5 MCP Tools (server.py)

#### Task 1.5.1: Implement save_script Tool
**File**: `server.py`
**Estimated Time**: 30 minutes
**Dependencies**: 1.4.1

**Implementation**:
```python
@mcp.tool()
def save_script(
    ctx: Context,
    name: str,
    code: str,
    description: str = "",
    params_schema: dict = None,
    category: str = "other",
    tags: list = None,
    overwrite: bool = False
) -> str:
    """
    Save a Python script to Blender for later execution.

    Args:
        name: Unique identifier (alphanumeric + underscores)
        code: Python source code
        description: What the script does
        params_schema: Parameter definitions
        category: generative, modeling, animation, utility, other
        tags: Searchable keywords
        overwrite: Replace existing script

    Returns:
        Success message with script info
    """
    try:
        blender = get_blender_connection()
        result = blender.send_command("save_script", {
            "name": name,
            "code": code,
            "description": description,
            "params_schema": params_schema,
            "category": category,
            "tags": tags or [],
            "overwrite": overwrite
        })

        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error saving script: {str(e)}")
        return f"Error saving script: {str(e)}"
```

---

#### Task 1.5.2: Implement Remaining MCP Tools
**File**: `server.py`
**Estimated Time**: 1.5 hours
**Dependencies**: 1.4.1

**Implementation**: Similar pattern for:
- `list_scripts()`
- `get_script()`
- `execute_saved_script()`
- `update_script()`
- `delete_script()`

---

### 1.6 Initialization and Cleanup

#### Task 1.6.1: Initialize Storage on Addon Register
**File**: `addon.py`
**Estimated Time**: 30 minutes
**Dependencies**: 1.1.1

**Implementation**:
```python
def register():
    # ... existing registration code ...

    # Initialize script management
    if not hasattr(bpy.types, "blendermcp_storage"):
        bpy.types.blendermcp_storage = ScriptStorageManager()
        print("Script storage initialized")

    # ... rest of registration
```

---

## Phase 1 Summary

**Total Estimated Time**: 12-15 hours

**Files Modified**:
1. `addon.py` (~500 LOC added)
   - ScriptStorageManager class
   - MetadataManager class
   - ScriptFileManager class
   - ParameterValidator class
   - ScriptExecutor class
   - 6 new command handlers
   - Registration code updates

2. `server.py` (~150 LOC added)
   - 6 new MCP tool functions

**Testing Requirements**:
- Unit tests for each manager class
- Integration tests for command flow
- End-to-end tests for MCP tools

**Success Criteria**:
- [ ] All 6 CRUD operations work
- [ ] Scripts persist across Blender sessions
- [ ] Parameters validated correctly
- [ ] Scripts execute successfully
- [ ] No breaking changes to existing functionality

---

## Phase 2 Tasks (Enhancements)

### 2.1 Enhanced Validation
- Add code syntax validation before saving
- Add dependency checking (Blender version, modules)
- Add script size limits

### 2.2 Better Error Reporting
- Line-by-line error highlighting
- Suggestions for common errors
- Error recovery strategies

### 2.3 UI Integration
- Add panel in Blender UI to view scripts
- Add buttons to execute saved scripts
- Add script editor integration

---

## Risk Mitigation

### High Risk Items

**1. File System Corruption**
- **Risk**: Metadata.json becomes corrupted
- **Mitigation**: Create backup before each write
- **Recovery**: Rebuild metadata from existing .py files

**2. Script Execution Hangs**
- **Risk**: Infinite loops freeze Blender
- **Mitigation**: Document timeout limitation (future enhancement)
- **Recovery**: Manual Blender restart required

**3. Parameter Injection Conflicts**
- **Risk**: Parameter names conflict with Blender globals
- **Mitigation**: Document reserved names, validate against blacklist
- **Recovery**: Rename parameters in script

### Medium Risk Items

**1. Cross-Platform Path Issues**
- **Risk**: Path separators differ on Windows/Unix
- **Mitigation**: Use `os.path.join()` everywhere
- **Testing**: Test on Windows, Mac, Linux

**2. Unicode in Scripts**
- **Risk**: Non-ASCII characters cause encoding errors
- **Mitigation**: Always use UTF-8 encoding
- **Testing**: Test with international characters

---

## Testing Strategy

### Unit Tests

```python
import unittest

class TestMetadataManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.metadata_path = os.path.join(self.temp_dir, "metadata.json")
        self.manager = MetadataManager(self.metadata_path)

    def test_add_script(self):
        script_info = {
            "name": "test_script",
            "description": "Test",
            "filename": "test_script.py"
        }
        self.manager.add_script(script_info)

        loaded = self.manager.get_script("test_script")
        self.assertEqual(loaded['name'], "test_script")
        self.assertIn('created_at', loaded)
        self.assertEqual(loaded['version'], "1.0")

    # ... more tests
```

### Integration Tests

```python
def test_end_to_end_workflow():
    """Test complete save -> execute -> update -> delete flow"""
    # Save script
    save_result = handle_save_script(
        name="test",
        code="print('Hello')",
        params_schema={"greeting": {"type": "str", "default": "Hello"}}
    )

    # Execute script
    exec_result = handle_execute_saved_script(
        name="test",
        params={"greeting": "Hi"}
    )
    assert exec_result['status'] == 'success'

    # Update script
    update_result = handle_update_script(
        name="test",
        description="Updated description"
    )

    # Delete script
    delete_result = handle_delete_script(name="test", confirm=True)
```

---

## Deployment Checklist

### Pre-Deployment
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] Documentation complete
- [ ] Code review complete
- [ ] Backward compatibility verified

### Deployment
- [ ] Create feature branch
- [ ] Commit changes with clear messages
- [ ] Push to repository
- [ ] Create pull request
- [ ] Review and approve
- [ ] Merge to main

### Post-Deployment
- [ ] Test in production environment
- [ ] Monitor for errors
- [ ] Gather user feedback
- [ ] Document known issues
- [ ] Plan Phase 2 features

---

## Appendix: File Change Summary

### addon.py Changes

**Lines Added**: ~500
**Sections Modified**:
1. Imports (add `io`, `re`, `json`, `datetime`)
2. New Classes (5 classes, ~400 LOC)
3. Command Handlers (6 methods, ~100 LOC)
4. Registration (initialize storage)

**Backward Compatibility**: ✅ No changes to existing functions

### server.py Changes

**Lines Added**: ~150
**Sections Modified**:
1. New MCP Tools (6 functions, ~150 LOC)

**Backward Compatibility**: ✅ All existing tools unchanged

---

**Document Status**: Complete
**Next**: Create test scenarios and code prototypes
