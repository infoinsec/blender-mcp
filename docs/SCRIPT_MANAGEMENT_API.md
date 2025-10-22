# Script Management API Specification

**Version**: 1.0
**Date**: 2025-10-22
**Related**: SCRIPT_MANAGEMENT_ARCHITECTURE.md

---

## Overview

This document specifies the complete API for the Script Management System, including:
- MCP tool signatures (server.py)
- Socket protocol commands (addon.py)
- Request/response formats
- Error codes and messages

---

## 1. MCP Tools (server.py)

### 1.1 `save_script()`

**Purpose**: Save a new Python script to Blender's script library

**Signature**:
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
        name: Unique identifier for the script (alphanumeric + underscores only)
        code: Python source code
        description: Human-readable description of what the script does
        params_schema: JSON schema defining expected parameters
        category: Script category (generative, modeling, animation, utility, other)
        tags: List of searchable keywords
        overwrite: If True, overwrite existing script with same name

    Returns:
        Success message with script details

    Raises:
        ValueError: If name is invalid or already exists (when overwrite=False)
        ConnectionError: If Blender connection fails
    """
```

**Example Usage**:
```python
result = save_script(
    ctx,
    name="flow_field",
    code="""
import bpy
import random

# Parameters injected as globals: line_width_mm, seed_count

def generate_flow_field():
    # Implementation...
    pass

generate_flow_field()
""",
    description="Generates flow field line art for 3D printing",
    params_schema={
        "line_width_mm": {
            "type": "float",
            "default": 0.4,
            "min": 0.2,
            "max": 1.0,
            "description": "Nozzle diameter"
        },
        "seed_count": {
            "type": "int",
            "default": 800,
            "min": 100,
            "max": 5000,
            "description": "Number of flow lines"
        }
    },
    category="generative",
    tags=["flow-field", "3d-printing"],
    overwrite=False
)
# Returns: "Script 'flow_field' saved successfully. Version 1.0"
```

**Response Format**:
```json
{
  "status": "success",
  "message": "Script 'flow_field' saved successfully",
  "script_info": {
    "name": "flow_field",
    "version": "1.0",
    "created_at": "2025-10-22T10:30:00Z",
    "filename": "flow_field.py",
    "params_count": 2
  }
}
```

---

### 1.2 `list_scripts()`

**Purpose**: List all saved scripts with their metadata

**Signature**:
```python
@mcp.tool()
def list_scripts(
    ctx: Context,
    category: str = None,
    tags: list = None
) -> str:
    """
    List all saved scripts with optional filtering.

    Args:
        category: Filter by category (generative, modeling, animation, utility, other)
        tags: Filter by tags (returns scripts matching ANY tag)

    Returns:
        Formatted list of scripts with metadata
    """
```

**Example Usage**:
```python
# List all scripts
result = list_scripts(ctx)

# List only generative scripts
result = list_scripts(ctx, category="generative")

# List scripts with specific tags
result = list_scripts(ctx, tags=["3d-printing", "parametric"])
```

**Response Format**:
```
Found 3 scripts:

1. flow_field (v1.2)
   Category: generative
   Description: Generates flow field line art for 3D printing
   Parameters: line_width_mm, seed_count, field_scale
   Tags: flow-field, 3d-printing
   Created: 2025-10-15 14:30:00
   Updated: 2025-10-20 09:15:00

2. voronoi_cells (v1.0)
   Category: generative
   Description: Creates voronoi cell structures
   Parameters: cell_count, border_thickness
   Tags: voronoi, procedural
   Created: 2025-10-18 11:00:00

3. parametric_surface (v2.1)
   Category: modeling
   Description: Generates mathematical surfaces
   Parameters: u_res, v_res, equation
   Tags: parametric, surface
   Created: 2025-10-10 08:45:00
   Updated: 2025-10-22 10:00:00
```

---

### 1.3 `get_script()`

**Purpose**: Retrieve full details and code for a specific script

**Signature**:
```python
@mcp.tool()
def get_script(
    ctx: Context,
    name: str
) -> str:
    """
    Retrieve the code and metadata for a saved script.

    Args:
        name: Script identifier

    Returns:
        Complete script information including source code

    Raises:
        ValueError: If script not found
    """
```

**Example Usage**:
```python
result = get_script(ctx, name="flow_field")
```

**Response Format**:
```
Script: flow_field (v1.2)
Category: generative
Author: Claude
Created: 2025-10-15 14:30:00
Updated: 2025-10-20 09:15:00

Description:
Generates flow field line art optimized for FDM 3D printing

Parameters:
- line_width_mm (float): Extrusion width matching nozzle diameter
  Default: 0.4, Range: [0.2, 1.0]

- seed_count (int): Number of flow line seeds
  Default: 800, Range: [100, 5000]

- field_scale (float): Noise field scale factor
  Default: 1.0, Range: [0.1, 5.0]

Tags: flow-field, line-art, 3d-printing, fdm

Dependencies:
- Blender: 3.0+
- Python modules: numpy

Code:
----------------------------------------
import bpy
import numpy as np
import random

# Parameters: line_width_mm, seed_count, field_scale
# ... (script code follows)
----------------------------------------
```

---

### 1.4 `execute_saved_script()`

**Purpose**: Execute a previously saved script with given parameters

**Signature**:
```python
@mcp.tool()
def execute_saved_script(
    ctx: Context,
    name: str,
    params: dict = None
) -> str:
    """
    Execute a previously saved script with given parameters.

    Args:
        name: Script identifier
        params: Dictionary of parameter values (validated against schema)

    Returns:
        Execution result including output and any generated data

    Raises:
        ValueError: If script not found or parameters invalid
        RuntimeError: If script execution fails
    """
```

**Example Usage**:
```python
# Execute with default parameters
result = execute_saved_script(ctx, name="flow_field")

# Execute with custom parameters
result = execute_saved_script(
    ctx,
    name="flow_field",
    params={
        "line_width_mm": 0.6,
        "seed_count": 1200,
        "field_scale": 1.5
    }
)
```

**Response Format (Success)**:
```
Script 'flow_field' executed successfully

Parameters used:
- line_width_mm: 0.6
- seed_count: 1200
- field_scale: 1.5

Output:
----------------------------------------
Generating flow field with 1200 seeds...
Created 1200 curve objects
Total line length: 45.3 meters
Estimated print time: 2h 15m
----------------------------------------

Execution time: 3.2s
Objects created: 1200 curves, 1 collection
```

**Response Format (Error)**:
```
Error executing script 'flow_field'

Error Type: Parameter Validation Error
Message: Parameter 'seed_count' must be an integer between 100 and 5000

Given parameters:
- line_width_mm: 0.6 (valid)
- seed_count: 10000 (INVALID: exceeds maximum of 5000)
- field_scale: 1.5 (valid)
```

---

### 1.5 `update_script()`

**Purpose**: Update an existing script's code or metadata

**Signature**:
```python
@mcp.tool()
def update_script(
    ctx: Context,
    name: str,
    code: str = None,
    description: str = None,
    params_schema: dict = None,
    category: str = None,
    tags: list = None
) -> str:
    """
    Update an existing script's code or metadata.
    Only provided fields will be updated.

    Args:
        name: Script identifier
        code: New Python source code (optional)
        description: New description (optional)
        params_schema: New parameter schema (optional)
        category: New category (optional)
        tags: New tags list (optional)

    Returns:
        Success message with updated version

    Raises:
        ValueError: If script not found
    """
```

**Example Usage**:
```python
# Update just the code
result = update_script(
    ctx,
    name="flow_field",
    code="""
# Improved version with better performance
import bpy
# ...
"""
)

# Update just the description
result = update_script(
    ctx,
    name="flow_field",
    description="Enhanced flow field generator with optimizations"
)

# Update multiple fields
result = update_script(
    ctx,
    name="flow_field",
    code="...",
    params_schema={...},
    tags=["flow-field", "3d-printing", "optimized"]
)
```

**Response Format**:
```
Script 'flow_field' updated successfully
Version: 1.2 → 1.3
Updated fields: code, params_schema
Updated at: 2025-10-22T15:30:00Z
```

---

### 1.6 `delete_script()`

**Purpose**: Delete a saved script

**Signature**:
```python
@mcp.tool()
def delete_script(
    ctx: Context,
    name: str,
    confirm: bool = True
) -> str:
    """
    Delete a saved script permanently.

    Args:
        name: Script identifier
        confirm: Safety confirmation (must be True)

    Returns:
        Confirmation message

    Raises:
        ValueError: If script not found or confirm=False
    """
```

**Example Usage**:
```python
# Delete a script (requires explicit confirmation)
result = delete_script(ctx, name="old_script", confirm=True)
```

**Response Format**:
```
Script 'old_script' deleted successfully
- Removed file: old_script.py
- Removed from metadata
- This action cannot be undone
```

---

## 2. Socket Protocol Commands (addon.py)

### 2.1 `save_script` Command

**Request**:
```json
{
  "type": "save_script",
  "params": {
    "name": "flow_field",
    "code": "import bpy\n# ...",
    "description": "Generates flow field line art",
    "params_schema": {
      "line_width_mm": {
        "type": "float",
        "default": 0.4,
        "min": 0.2,
        "max": 1.0
      }
    },
    "category": "generative",
    "tags": ["flow-field", "3d-printing"],
    "overwrite": false
  }
}
```

**Response (Success)**:
```json
{
  "status": "success",
  "result": {
    "message": "Script saved successfully",
    "script_info": {
      "name": "flow_field",
      "filename": "flow_field.py",
      "version": "1.0",
      "created_at": "2025-10-22T10:30:00Z"
    }
  }
}
```

**Response (Error - Name Exists)**:
```json
{
  "status": "error",
  "message": "Script 'flow_field' already exists. Use overwrite=true to replace it."
}
```

**Response (Error - Invalid Name)**:
```json
{
  "status": "error",
  "message": "Invalid script name 'my-script'. Only alphanumeric characters and underscores allowed."
}
```

---

### 2.2 `list_scripts` Command

**Request**:
```json
{
  "type": "list_scripts",
  "params": {
    "category": "generative",
    "tags": ["3d-printing"]
  }
}
```

**Response**:
```json
{
  "status": "success",
  "result": {
    "count": 2,
    "scripts": [
      {
        "name": "flow_field",
        "version": "1.2",
        "description": "Generates flow field line art",
        "category": "generative",
        "tags": ["flow-field", "3d-printing"],
        "param_count": 3,
        "created_at": "2025-10-15T14:30:00Z",
        "updated_at": "2025-10-20T09:15:00Z"
      },
      {
        "name": "support_generator",
        "version": "1.0",
        "description": "Generates 3D print supports",
        "category": "utility",
        "tags": ["3d-printing", "supports"],
        "param_count": 5,
        "created_at": "2025-10-19T16:00:00Z"
      }
    ]
  }
}
```

---

### 2.3 `get_script` Command

**Request**:
```json
{
  "type": "get_script",
  "params": {
    "name": "flow_field"
  }
}
```

**Response**:
```json
{
  "status": "success",
  "result": {
    "name": "flow_field",
    "filename": "flow_field.py",
    "description": "Generates flow field line art for 3D printing",
    "version": "1.2",
    "category": "generative",
    "author": "Claude",
    "tags": ["flow-field", "line-art", "3d-printing"],
    "created_at": "2025-10-15T14:30:00Z",
    "updated_at": "2025-10-20T09:15:00Z",
    "params_schema": {
      "line_width_mm": {
        "type": "float",
        "default": 0.4,
        "min": 0.2,
        "max": 1.0,
        "description": "Nozzle diameter"
      },
      "seed_count": {
        "type": "int",
        "default": 800,
        "min": 100,
        "max": 5000,
        "description": "Number of seeds"
      }
    },
    "code": "import bpy\nimport random\n\n# Full script code here...",
    "dependencies": {
      "blender_version": "3.0",
      "python_modules": ["numpy"]
    }
  }
}
```

---

### 2.4 `execute_saved_script` Command

**Request**:
```json
{
  "type": "execute_saved_script",
  "params": {
    "name": "flow_field",
    "params": {
      "line_width_mm": 0.6,
      "seed_count": 1200
    }
  }
}
```

**Response (Success)**:
```json
{
  "status": "success",
  "result": {
    "executed": true,
    "script_name": "flow_field",
    "parameters_used": {
      "line_width_mm": 0.6,
      "seed_count": 1200,
      "field_scale": 1.0
    },
    "output": "Generating flow field...\nCreated 1200 curves\nDone!",
    "execution_time": 3.24,
    "objects_created": ["FlowField_001", "FlowField_002"],
    "collections_created": ["Flow Field Output"]
  }
}
```

**Response (Parameter Error)**:
```json
{
  "status": "error",
  "message": "Parameter validation failed",
  "details": {
    "invalid_params": [
      {
        "name": "seed_count",
        "error": "Value 10000 exceeds maximum of 5000",
        "given": 10000,
        "expected": "int in range [100, 5000]"
      }
    ],
    "valid_params": ["line_width_mm"]
  }
}
```

**Response (Execution Error)**:
```json
{
  "status": "error",
  "message": "Script execution failed",
  "error_type": "runtime",
  "error_message": "division by zero",
  "traceback": "Traceback (most recent call last):\n  File \"<string>\", line 45, in generate\nZeroDivisionError: division by zero",
  "line_number": 45
}
```

---

### 2.5 `update_script` Command

**Request**:
```json
{
  "type": "update_script",
  "params": {
    "name": "flow_field",
    "code": "import bpy\n# Updated code...",
    "description": "Enhanced flow field generator"
  }
}
```

**Response**:
```json
{
  "status": "success",
  "result": {
    "message": "Script updated successfully",
    "name": "flow_field",
    "old_version": "1.2",
    "new_version": "1.3",
    "updated_fields": ["code", "description", "updated_at"],
    "updated_at": "2025-10-22T15:30:00Z"
  }
}
```

---

### 2.6 `delete_script` Command

**Request**:
```json
{
  "type": "delete_script",
  "params": {
    "name": "old_script",
    "confirm": true
  }
}
```

**Response**:
```json
{
  "status": "success",
  "result": {
    "message": "Script deleted successfully",
    "name": "old_script",
    "deleted_file": "old_script.py",
    "deleted_at": "2025-10-22T16:00:00Z"
  }
}
```

**Response (Confirmation Required)**:
```json
{
  "status": "error",
  "message": "Deletion requires explicit confirmation. Set confirm=true to proceed."
}
```

---

## 3. Error Codes and Messages

### 3.1 Standard Error Codes

| Code | Name | Description | HTTP Equiv |
|------|------|-------------|-----------|
| `SCRIPT_NOT_FOUND` | Script Not Found | Script with given name doesn't exist | 404 |
| `SCRIPT_EXISTS` | Script Already Exists | Script name already in use (when overwrite=false) | 409 |
| `INVALID_NAME` | Invalid Script Name | Name contains invalid characters or format | 400 |
| `INVALID_PARAMS` | Invalid Parameters | Parameters don't match schema | 400 |
| `SYNTAX_ERROR` | Script Syntax Error | Python syntax error in script code | 400 |
| `RUNTIME_ERROR` | Script Runtime Error | Error during script execution | 500 |
| `FILE_ERROR` | File System Error | Error reading/writing script files | 500 |
| `METADATA_ERROR` | Metadata Error | Error with metadata.json | 500 |
| `CONNECTION_ERROR` | Connection Error | Blender connection lost | 503 |

### 3.2 Error Response Format

```json
{
  "status": "error",
  "error_code": "INVALID_PARAMS",
  "message": "Parameter validation failed",
  "details": {
    "script_name": "flow_field",
    "invalid_params": [
      {
        "name": "seed_count",
        "error": "Value must be an integer",
        "given": "1000.5",
        "expected": "int"
      }
    ]
  },
  "timestamp": "2025-10-22T16:30:00Z"
}
```

---

## 4. Validation Rules

### 4.1 Script Name Validation

```python
import re

def validate_script_name(name: str) -> tuple[bool, str]:
    """
    Validate script name.

    Returns:
        (is_valid, error_message)
    """
    if not isinstance(name, str):
        return False, "Name must be a string"

    if len(name) < 1:
        return False, "Name cannot be empty"

    if len(name) > 64:
        return False, "Name cannot exceed 64 characters"

    if not re.match(r'^[a-zA-Z0-9_]+$', name):
        return False, "Name can only contain letters, numbers, and underscores"

    if name in ['__init__', 'metadata', 'config', 'test']:
        return False, f"'{name}' is a reserved name"

    return True, ""
```

### 4.2 Parameter Type Validation

```python
TYPE_VALIDATORS = {
    'int': lambda v: isinstance(v, int) and not isinstance(v, bool),
    'float': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    'str': lambda v: isinstance(v, str),
    'bool': lambda v: isinstance(v, bool),
    'list': lambda v: isinstance(v, list),
    'dict': lambda v: isinstance(v, dict)
}

def validate_parameter(name: str, value: any, schema: dict) -> tuple[bool, str]:
    """
    Validate a parameter value against its schema.

    Returns:
        (is_valid, error_message)
    """
    # Type check
    expected_type = schema.get('type', 'str')
    validator = TYPE_VALIDATORS.get(expected_type)

    if not validator(value):
        return False, f"Expected {expected_type}, got {type(value).__name__}"

    # Range check for numbers
    if expected_type in ['int', 'float']:
        if 'min' in schema and value < schema['min']:
            return False, f"Value {value} below minimum {schema['min']}"

        if 'max' in schema and value > schema['max']:
            return False, f"Value {value} exceeds maximum {schema['max']}"

    # Length check for strings
    if expected_type == 'str':
        if 'min_length' in schema and len(value) < schema['min_length']:
            return False, f"String too short (min: {schema['min_length']})"

        if 'max_length' in schema and len(value) > schema['max_length']:
            return False, f"String too long (max: {schema['max_length']})"

    return True, ""
```

---

## 5. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2025-10-22 | Initial API specification |

---

**Document Status**: Complete
**Next Steps**: Implementation Plan
