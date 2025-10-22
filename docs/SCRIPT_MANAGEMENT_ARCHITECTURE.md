# Script Management System - Architecture Document

**Version**: 1.0
**Date**: 2025-10-22
**Status**: Research Complete - Ready for Implementation

---

## Executive Summary

This document outlines the architecture for a Script Management System for blender-mcp, enabling persistent storage and parameterized execution of Python scripts within Blender. This feature addresses the inefficiency of repeatedly sending long scripts through the `execute_blender_code` tool.

### Key Benefits

- **Reduced Network Traffic**: Scripts stored once, executed many times
- **Parameterization**: Change parameters without resending code
- **Library Management**: Build reusable script collections
- **Version Control Ready**: Scripts can be exported/imported
- **Improved Workflow**: Ideal for iterative generative art workflows

---

## 1. Current Architecture Analysis

### 1.1 Existing Components

**MCP Server** (`src/blender_mcp/server.py`):
- FastMCP framework
- Socket-based communication with Blender
- Tools: `execute_blender_code()`, `get_scene_info()`, `get_viewport_screenshot()`
- Asset integrations: PolyHaven, Sketchfab, Hyper3D

**Blender Addon** (`addon.py`):
- TCP socket server (default: localhost:9876)
- JSON command protocol
- Thread-based client handling
- Command execution in main Blender thread via `bpy.app.timers`

### 1.2 Current Limitation

Every code execution requires:
1. Serializing entire script as JSON
2. Sending over TCP socket
3. Parsing and executing
4. No persistence between sessions

---

## 2. Storage Architecture Design

### 2.1 Comparison of Storage Options

| Option | Location | Persistence | Pros | Cons |
|--------|----------|-------------|------|------|
| **Text Blocks** (`bpy.data.texts`) | Inside .blend files | Per-file | - Native Blender API<br>- Integrated with UI<br>- Version controlled with .blend | - Not global<br>- Lost if .blend not saved<br>- Limited to file scope |
| **External Files** (`bpy.utils.user_resource('SCRIPTS')`) | User scripts directory | Global | - Shared across files<br>- Independent of .blend<br>- Easy file management | - Path management<br>- Cross-platform issues<br>- Requires I/O |
| **Addon Data Directory** | Addon-specific folder | Global | - Clean separation<br>- Easy to locate<br>- Addon-scoped | - Custom path management<br>- Requires creation |

### 2.2 **Recommended Approach: Hybrid Storage**

**Primary Storage**: Custom addon data directory
**Metadata**: JSON file in addon directory
**Script Files**: Individual `.py` files in scripts subdirectory

```
~/.config/blender/[version]/scripts/addons/blendermcp/
├── scripts/
│   ├── flow_field.py
│   ├── voronoi_cells.py
│   └── parametric_surface.py
├── metadata.json
└── __init__.py
```

**Why Hybrid?**
1. Scripts accessible outside Blender (version control, editing)
2. Metadata in single file for quick lookups
3. Not tied to specific .blend files
4. Clean addon installation/uninstallation

### 2.3 Storage Implementation Details

**Metadata JSON Structure**:
```json
{
  "scripts": {
    "flow_field": {
      "name": "flow_field",
      "description": "Generates flow field line art for 3D printing",
      "filename": "flow_field.py",
      "version": "1.0",
      "created_at": "2025-10-22T10:30:00Z",
      "updated_at": "2025-10-22T10:30:00Z",
      "author": "Claude",
      "category": "generative",
      "tags": ["flow-field", "line-art", "3d-printing"],
      "params_schema": {
        "line_width_mm": {
          "type": "float",
          "default": 0.4,
          "min": 0.2,
          "max": 1.0,
          "description": "Nozzle diameter in mm"
        },
        "seed_count": {
          "type": "int",
          "default": 800,
          "min": 100,
          "max": 5000,
          "description": "Number of flow lines"
        }
      }
    }
  }
}
```

**Script File Format** (flow_field.py):
```python
"""
Flow Field Generator
Generates flow field line art for 3D printing

Parameters expected via globals:
- line_width_mm: float (0.2-1.0)
- seed_count: int (100-5000)
"""

import bpy
import random
import math

# Access parameters from global namespace
width = line_width_mm  # Injected by execution system
seeds = seed_count      # Injected by execution system

# Script implementation
def generate_flow_field():
    # ... implementation ...
    pass

# Execute
generate_flow_field()
```

---

## 3. Script Execution Architecture

### 3.1 Parameter Injection Methods Comparison

| Method | Security | Isolation | Complexity | Recommended |
|--------|----------|-----------|------------|-------------|
| **Global Injection** | Low | Poor | Low | ✓ (for now) |
| **Function Wrapping** | Medium | Good | Medium | Future |
| **Context Object** | High | Excellent | High | Future |

### 3.2 **Recommended: Global Injection (Phase 1)**

**Why Start Simple?**
- Blender scripts traditionally use globals (`bpy`, `C`, `D`)
- Easy migration from `execute_blender_code()`
- Minimal code changes
- Sufficient for controlled environment

**Implementation**:
```python
def execute_saved_script(script_name, params):
    """Execute a saved script with parameters"""
    # Load script code from file
    script_code = load_script_code(script_name)

    # Create execution namespace
    namespace = {
        "bpy": bpy,
        "mathutils": mathutils,
        # Inject parameters as globals
        **params
    }

    # Capture output
    import io
    from contextlib import redirect_stdout

    capture_buffer = io.StringIO()
    with redirect_stdout(capture_buffer):
        exec(script_code, namespace)

    return {
        "executed": True,
        "result": capture_buffer.getvalue()
    }
```

### 3.3 Error Handling Strategy

**Three Error Types**:

1. **Syntax Errors** (Pre-execution):
```python
try:
    compile(script_code, script_name, 'exec')
except SyntaxError as e:
    return {
        "status": "error",
        "error_type": "syntax",
        "message": str(e),
        "line": e.lineno
    }
```

2. **Runtime Errors** (During execution):
```python
try:
    exec(script_code, namespace)
except Exception as e:
    return {
        "status": "error",
        "error_type": "runtime",
        "message": str(e),
        "traceback": traceback.format_exc()
    }
```

3. **Parameter Errors** (Before execution):
```python
def validate_params(params, schema):
    """Validate parameters against schema"""
    errors = []
    for name, rules in schema.items():
        if name not in params:
            if 'default' in rules:
                params[name] = rules['default']
            else:
                errors.append(f"Missing required parameter: {name}")
        else:
            value = params[name]
            if 'type' in rules:
                expected_type = rules['type']
                if expected_type == 'float' and not isinstance(value, (int, float)):
                    errors.append(f"{name} must be a number")
                # ... more validations

    return errors
```

---

## 4. Metadata Schema Design

### 4.1 Complete Schema Definition

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "scripts": {
      "type": "object",
      "patternProperties": {
        "^[a-zA-Z0-9_]+$": {
          "type": "object",
          "required": ["name", "filename", "version", "created_at"],
          "properties": {
            "name": {
              "type": "string",
              "pattern": "^[a-zA-Z0-9_]+$",
              "description": "Unique script identifier"
            },
            "description": {
              "type": "string",
              "description": "Human-readable description"
            },
            "filename": {
              "type": "string",
              "pattern": "^[a-zA-Z0-9_]+\\.py$",
              "description": "Script filename in scripts directory"
            },
            "version": {
              "type": "string",
              "pattern": "^\\d+\\.\\d+(\\.\\d+)?$",
              "description": "Semantic version"
            },
            "created_at": {
              "type": "string",
              "format": "date-time",
              "description": "ISO 8601 timestamp"
            },
            "updated_at": {
              "type": "string",
              "format": "date-time"
            },
            "author": {
              "type": "string",
              "description": "Script creator"
            },
            "category": {
              "type": "string",
              "enum": ["generative", "modeling", "animation", "utility", "other"],
              "description": "Script category"
            },
            "tags": {
              "type": "array",
              "items": {"type": "string"},
              "description": "Searchable keywords"
            },
            "params_schema": {
              "type": "object",
              "patternProperties": {
                "^[a-zA-Z_][a-zA-Z0-9_]*$": {
                  "type": "object",
                  "required": ["type"],
                  "properties": {
                    "type": {
                      "type": "string",
                      "enum": ["int", "float", "str", "bool", "list", "dict"]
                    },
                    "default": {
                      "description": "Default value if not provided"
                    },
                    "min": {"type": "number"},
                    "max": {"type": "number"},
                    "description": {"type": "string"},
                    "required": {"type": "boolean"}
                  }
                }
              }
            },
            "dependencies": {
              "type": "object",
              "properties": {
                "blender_version": {
                  "type": "string",
                  "pattern": "^\\d+\\.\\d+$"
                },
                "addons": {
                  "type": "array",
                  "items": {"type": "string"}
                },
                "python_modules": {
                  "type": "array",
                  "items": {"type": "string"}
                }
              }
            }
          }
        }
      }
    }
  }
}
```

### 4.2 Example Metadata Entry

```json
{
  "scripts": {
    "flow_field": {
      "name": "flow_field",
      "description": "Generates flow field line art optimized for FDM 3D printing",
      "filename": "flow_field.py",
      "version": "1.2.0",
      "created_at": "2025-10-15T14:30:00Z",
      "updated_at": "2025-10-20T09:15:00Z",
      "author": "Claude",
      "category": "generative",
      "tags": ["flow-field", "line-art", "3d-printing", "fdm"],
      "params_schema": {
        "line_width_mm": {
          "type": "float",
          "default": 0.4,
          "min": 0.2,
          "max": 1.0,
          "description": "Extrusion width matching nozzle diameter"
        },
        "seed_count": {
          "type": "int",
          "default": 800,
          "min": 100,
          "max": 5000,
          "description": "Number of flow line seeds"
        },
        "field_scale": {
          "type": "float",
          "default": 1.0,
          "min": 0.1,
          "max": 5.0,
          "description": "Noise field scale factor"
        },
        "random_seed": {
          "type": "int",
          "default": 42,
          "description": "Random seed for reproducibility"
        }
      },
      "dependencies": {
        "blender_version": "3.0",
        "python_modules": ["numpy"]
      }
    }
  }
}
```

---

## 5. System Integration Points

### 5.1 Path Management

```python
import os
import bpy

def get_addon_scripts_path():
    """Get the path to the addon's scripts directory"""
    # Get the directory where this addon is installed
    addon_dir = os.path.dirname(os.path.realpath(__file__))
    scripts_dir = os.path.join(addon_dir, "scripts")

    # Create if doesn't exist
    os.makedirs(scripts_dir, exist_ok=True)

    return scripts_dir

def get_metadata_path():
    """Get the path to metadata.json"""
    addon_dir = os.path.dirname(os.path.realpath(__file__))
    return os.path.join(addon_dir, "metadata.json")
```

### 5.2 Thread Safety Considerations

**Current Architecture**: Commands executed in main thread via `bpy.app.timers`

**Script Management Operations**:
- **Read-Only** (list, get): Can be done in socket thread
- **Write** (save, update, delete): Should use file locking

**Implementation**:
```python
import fcntl  # Unix
import msvcrt  # Windows

class MetadataManager:
    def __init__(self, metadata_path):
        self.path = metadata_path
        self.lock_path = metadata_path + ".lock"

    def _acquire_lock(self, file_handle):
        """Acquire file lock (cross-platform)"""
        if os.name == 'nt':  # Windows
            msvcrt.locking(file_handle.fileno(), msvcrt.LK_LOCK, 1)
        else:  # Unix/Linux/Mac
            fcntl.flock(file_handle, fcntl.LOCK_EX)

    def save_script_metadata(self, script_info):
        """Thread-safe metadata update"""
        with open(self.path, 'r+') as f:
            self._acquire_lock(f)
            try:
                metadata = json.load(f)
                metadata['scripts'][script_info['name']] = script_info
                f.seek(0)
                f.truncate()
                json.dump(metadata, f, indent=2)
            finally:
                # Lock released when file closed
                pass
```

---

## 6. Reference Implementation Analysis

### 6.1 cwahlfeldt/blender-mcp

**Architecture**:
- Headless Blender execution
- Filesystem-based storage
- MCP tools: `add_script`, `edit_script`, `execute_script`, `remove_script`

**Key Differences from Our Approach**:

| Aspect | cwahlfeldt | Our Approach |
|--------|------------|--------------|
| **Blender Mode** | Headless | Live Instance |
| **Storage** | `script_files/scripts/` | Addon directory |
| **Execution** | Spawn new process | In-memory via socket |
| **Metadata** | `metadata.json` | `metadata.json` (similar) |
| **Results** | Saved to `results/` | Returned via socket |

**What We Can Adapt**:
1. Metadata JSON structure
2. Script file naming conventions
3. Tool naming (`add_script`, `execute_script`, etc.)
4. Error handling patterns

**What We Must Change**:
1. No process spawning (use existing socket)
2. Real-time execution in live Blender
3. Results returned immediately, not saved to disk

---

## 7. Security Considerations

### 7.1 Security Threats

| Threat | Risk Level | Mitigation |
|--------|-----------|------------|
| **Arbitrary Code Execution** | High (by design) | Trust-based (same as `execute_blender_code`) |
| **Path Traversal** | Medium | Validate script names |
| **Metadata Injection** | Low | JSON schema validation |
| **Resource Exhaustion** | Medium | Execution timeouts |
| **File System Pollution** | Low | Restricted to addon directory |

### 7.2 Security Measures

**1. Script Name Validation**:
```python
import re

def is_valid_script_name(name):
    """Validate script name to prevent path traversal"""
    # Only allow alphanumeric and underscores
    if not re.match(r'^[a-zA-Z0-9_]+$', name):
        return False

    # Prevent reserved names
    if name in ['__init__', 'metadata', 'config']:
        return False

    # Check length
    if len(name) < 1 or len(name) > 64:
        return False

    return True
```

**2. Parameter Validation**:
```python
def validate_parameter_type(value, expected_type):
    """Type-safe parameter validation"""
    type_map = {
        'int': int,
        'float': (int, float),
        'str': str,
        'bool': bool,
        'list': list,
        'dict': dict
    }

    expected_python_type = type_map.get(expected_type)
    if expected_python_type is None:
        raise ValueError(f"Unknown type: {expected_type}")

    return isinstance(value, expected_python_type)
```

**3. Execution Timeout** (Future Enhancement):
```python
import signal

class TimeoutException(Exception):
    pass

def timeout_handler(signum, frame):
    raise TimeoutException("Script execution timed out")

def execute_with_timeout(code, namespace, timeout=30):
    """Execute code with timeout (Unix only)"""
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(timeout)
    try:
        exec(code, namespace)
    finally:
        signal.alarm(0)  # Disable alarm
```

### 7.3 Security Best Practices

1. **Trust Model**: Same as `execute_blender_code` - user must trust MCP client
2. **No Sandboxing**: Full Blender API access (required for functionality)
3. **File Isolation**: Scripts only stored in addon directory
4. **Metadata Validation**: All metadata validated against JSON schema
5. **User Awareness**: Document that saved scripts persist and can be reviewed

---

## 8. Future Enhancements

### 8.1 Phase 2 Features (Post-MVP)

**Script Versioning**:
- Keep history of script changes
- Rollback to previous versions
- Diff between versions

**Script Import/Export**:
- Export scripts as `.zip` with metadata
- Import from file or URL
- Share scripts between installations

**Script Marketplace**:
- Community script repository
- Rating and reviews
- Automatic updates

**Enhanced Parameter Types**:
- Blender-specific types (Object, Material, Collection)
- Enums from Blender properties
- File path pickers

**Dependency Management**:
- Automatic Blender version checking
- Python module installation
- Addon requirement validation

### 8.2 Advanced Execution Models

**Namespace Isolation** (Phase 2):
```python
def execute_with_isolation(script_code, params):
    """Execute script in isolated namespace"""
    import types

    # Create clean module
    module = types.ModuleType("__script__")
    module.__dict__['bpy'] = bpy
    module.__dict__['params'] = params

    # Execute in module namespace
    exec(script_code, module.__dict__)

    # Return module for inspection
    return module
```

**Async Execution** (Phase 3):
```python
import threading

def execute_async(script_name, params, callback):
    """Execute script asynchronously"""
    def run():
        result = execute_saved_script(script_name, params)
        callback(result)

    thread = threading.Thread(target=run)
    thread.start()
    return {"status": "started", "async": True}
```

---

## 9. Migration Path

### 9.1 Backward Compatibility

**Guarantee**: `execute_blender_code()` continues to work exactly as before

**No Breaking Changes**:
- All existing tools unchanged
- New tools are additive
- Existing MCP clients unaffected

### 9.2 Migration Examples

**Before** (Current):
```python
# User must send full script every time
result = execute_blender_code(ctx, code="""
import bpy
line_width_mm = 0.4
seed_count = 800
# ... 200 lines of code ...
""")

# Change parameters, resend entire script
result = execute_blender_code(ctx, code="""
import bpy
line_width_mm = 0.6
seed_count = 1200
# ... 200 lines of code ...
""")
```

**After** (With Script Management):
```python
# Save once
save_script(ctx,
    name="flow_field",
    code="""# ... 200 lines of code ...""",
    params_schema={
        "line_width_mm": {"type": "float", "default": 0.4},
        "seed_count": {"type": "int", "default": 800}
    }
)

# Execute with different parameters
execute_saved_script(ctx, name="flow_field",
    params={"line_width_mm": 0.4, "seed_count": 800})

execute_saved_script(ctx, name="flow_field",
    params={"line_width_mm": 0.6, "seed_count": 1200})
```

---

## 10. Performance Considerations

### 10.1 Benchmarks (Estimated)

| Operation | Current Method | Script Management | Improvement |
|-----------|---------------|-------------------|-------------|
| **Send 5KB Script** | ~50ms | ~5ms (name only) | 10x faster |
| **Send 50KB Script** | ~500ms | ~5ms | 100x faster |
| **Change Parameters** | Full resend | Params only | 10-100x faster |
| **List Scripts** | N/A | ~10ms | N/A |

### 10.2 Optimization Strategies

**Lazy Loading**:
```python
class ScriptManager:
    def __init__(self):
        self._script_cache = {}

    def load_script(self, name):
        """Load script with caching"""
        if name not in self._script_cache:
            path = os.path.join(get_addon_scripts_path(), f"{name}.py")
            with open(path, 'r') as f:
                self._script_cache[name] = f.read()
        return self._script_cache[name]
```

**Metadata Caching**:
```python
class MetadataManager:
    def __init__(self):
        self._metadata = None
        self._metadata_mtime = 0

    def get_metadata(self):
        """Load metadata with file modification check"""
        path = get_metadata_path()
        mtime = os.path.getmtime(path)

        if self._metadata is None or mtime > self._metadata_mtime:
            with open(path, 'r') as f:
                self._metadata = json.load(f)
            self._metadata_mtime = mtime

        return self._metadata
```

---

## 11. Summary and Recommendations

### 11.1 Recommended Architecture

**Storage**: Filesystem-based in addon directory
**Metadata**: Single JSON file
**Execution**: Global parameter injection
**Security**: Validation + trust model
**Performance**: Caching + lazy loading

### 11.2 Implementation Priorities

**Phase 1 (MVP)**:
1. Basic CRUD operations (save, list, get, delete, execute)
2. Global parameter injection
3. Simple metadata schema
4. File-based storage

**Phase 2**:
1. Script import/export
2. Enhanced parameter validation
3. Execution history
4. Better error reporting

**Phase 3**:
1. Script versioning
2. Namespace isolation
3. Async execution
4. Community features

### 11.3 Success Criteria

The script management system will be considered successful when:

1. ✅ Scripts can be saved and retrieved by name
2. ✅ Parameters can be changed without resending code
3. ✅ Metadata is properly tracked and searchable
4. ✅ Execution is at least 10x faster for parameter-only changes
5. ✅ No breaking changes to existing functionality
6. ✅ Security measures prevent common attacks
7. ✅ Documentation enables users to create and manage scripts
8. ✅ Scripts persist across Blender sessions

---

## 12. Next Steps

1. **Review and Approve Architecture** (Stakeholder review)
2. **Create API Specification** (Detailed tool signatures)
3. **Develop Implementation Plan** (Task breakdown)
4. **Build Prototypes** (Proof of concept)
5. **Implement Phase 1** (MVP features)
6. **Test and Iterate** (User feedback)
7. **Document and Release** (User guides)

---

**Document Version**: 1.0
**Last Updated**: 2025-10-22
**Authors**: Research Team
**Status**: Complete - Awaiting Implementation Approval
