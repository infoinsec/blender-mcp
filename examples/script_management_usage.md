# Script Management System - Usage Examples

This document provides practical examples of using the Script Management System for various workflows.

---

## Example 1: Hello World

**Objective**: Basic script creation and execution

### Step 1: Save the Script

```python
from mcp import Context

result = save_script(
    ctx=Context(),
    name="hello_world",
    code="""
import bpy
print("Hello from Blender!")
print(f"Current scene: {bpy.context.scene.name}")
print(f"Object count: {len(bpy.context.scene.objects)}")
""",
    description="Simple hello world script",
    category="utility"
)

print(result)
# Output: Script 'hello_world' saved successfully. Version 1.0
```

### Step 2: Execute the Script

```python
result = execute_saved_script(
    ctx=Context(),
    name="hello_world"
)

print(result)
# Output:
# Script 'hello_world' executed successfully
#
# Output:
# ----------------------------------------
# Hello from Blender!
# Current scene: Scene
# Object count: 3
# ----------------------------------------
```

### Step 3: Clean Up

```python
result = delete_script(
    ctx=Context(),
    name="hello_world",
    confirm=True
)

print(result)
# Output: Script 'hello_world' deleted successfully
```

---

## Example 2: Parametric Cube Generator

**Objective**: Create a script with parameters for procedural modeling

### Save the Script

```python
save_script(
    ctx,
    name="parametric_cube",
    code="""
import bpy

# Parameters: size, subdivisions, color
print(f"Creating cube: size={size}, subdivisions={subdivisions}")

# Create cube
bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, 0))
cube = bpy.context.active_object
cube.name = f"Cube_size_{size}"

# Add subdivision surface
if subdivisions > 0:
    mod = cube.modifiers.new(name="Subsurf", type='SUBSURF')
    mod.levels = subdivisions
    mod.render_levels = subdivisions

# Apply color if specified
if color:
    # Create material
    mat = bpy.data.materials.new(name=f"Material_{cube.name}")
    mat.use_nodes = True

    # Get principled BSDF
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        # Set color (convert from hex or use tuple)
        if isinstance(color, str):
            # Assume hex color like "#FF0000"
            r = int(color[1:3], 16) / 255
            g = int(color[3:5], 16) / 255
            b = int(color[5:7], 16) / 255
            bsdf.inputs['Base Color'].default_value = (r, g, b, 1.0)
        else:
            # Assume RGB tuple
            bsdf.inputs['Base Color'].default_value = (*color, 1.0)

    # Assign material
    cube.data.materials.append(mat)

print(f"✓ Created: {cube.name}")
""",
    description="Create a parametric cube with subdivisions and color",
    params_schema={
        "size": {
            "type": "float",
            "default": 2.0,
            "min": 0.1,
            "max": 100.0,
            "description": "Cube size"
        },
        "subdivisions": {
            "type": "int",
            "default": 0,
            "min": 0,
            "max": 5,
            "description": "Subdivision levels"
        },
        "color": {
            "type": "list",
            "default": [0.8, 0.2, 0.2],
            "description": "RGB color tuple [0-1, 0-1, 0-1]"
        }
    },
    category="modeling",
    tags=["cube", "procedural", "parametric"]
)
```

### Execute with Different Parameters

```python
# Small cube, no subdivisions
execute_saved_script(ctx, name="parametric_cube", params={
    "size": 1.0,
    "subdivisions": 0,
    "color": [1.0, 0.0, 0.0]  # Red
})

# Large cube with subdivisions
execute_saved_script(ctx, name="parametric_cube", params={
    "size": 5.0,
    "subdivisions": 3,
    "color": [0.0, 0.0, 1.0]  # Blue
})

# Medium cube
execute_saved_script(ctx, name="parametric_cube", params={
    "size": 2.5,
    "subdivisions": 1,
    "color": [0.0, 1.0, 0.0]  # Green
})
```

---

## Example 3: Flow Field for 3D Printing

**Objective**: Complete workflow for generative art

### Save the Flow Field Generator

```python
# Load the code from the example file
with open("examples/flow_field_example.py", "r") as f:
    flow_field_code = f.read()

save_script(
    ctx,
    name="flow_field",
    code=flow_field_code,
    description="Generates flow field line art optimized for FDM 3D printing",
    params_schema={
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
        },
        "bounds_size": {
            "type": "float",
            "default": 100.0,
            "min": 10.0,
            "max": 200.0,
            "description": "Size of generation bounds in mm"
        }
    },
    category="generative",
    tags=["flow-field", "line-art", "3d-printing", "fdm", "generative"],
    author="Claude"
)
```

### Test Different Nozzle Sizes

```python
# 0.2mm nozzle - fine detail
execute_saved_script(ctx, name="flow_field", params={
    "line_width_mm": 0.2,
    "seed_count": 1500,
    "random_seed": 100
})

# 0.4mm nozzle - standard
execute_saved_script(ctx, name="flow_field", params={
    "line_width_mm": 0.4,
    "seed_count": 1000,
    "random_seed": 200
})

# 0.6mm nozzle - thick lines
execute_saved_script(ctx, name="flow_field", params={
    "line_width_mm": 0.6,
    "seed_count": 500,
    "random_seed": 300
})
```

### Iterate on Field Variations

```python
# Tight, detailed field
execute_saved_script(ctx, name="flow_field", params={
    "field_scale": 0.5,
    "seed_count": 2000,
    "random_seed": 1
})

# Medium complexity
execute_saved_script(ctx, name="flow_field", params={
    "field_scale": 1.0,
    "seed_count": 1000,
    "random_seed": 2
})

# Large, flowing patterns
execute_saved_script(ctx, name="flow_field", params={
    "field_scale": 3.0,
    "seed_count": 500,
    "random_seed": 3
})
```

---

## Example 4: Script Library Management

**Objective**: Organize and discover scripts

### List All Scripts

```python
result = list_scripts(ctx)
print(result)

# Output:
# Found 5 scripts:
#
# 1. flow_field (v1.2)
#    Category: generative
#    Description: Generates flow field line art for 3D printing
#    Parameters: line_width_mm, seed_count, field_scale, random_seed, bounds_size
#    Tags: flow-field, 3d-printing
#    Created: 2025-10-15 14:30:00
#
# 2. parametric_cube (v1.0)
#    Category: modeling
#    ...
```

### Filter by Category

```python
# Get only generative scripts
generative_scripts = list_scripts(ctx, category="generative")

# Get only modeling scripts
modeling_scripts = list_scripts(ctx, category="modeling")
```

### Filter by Tags

```python
# Find all 3D printing related scripts
printing_scripts = list_scripts(ctx, tags=["3d-printing"])

# Find parametric or procedural scripts
parametric_scripts = list_scripts(ctx, tags=["parametric", "procedural"])
```

### Retrieve Script Details

```python
# Get complete information about a script
details = get_script(ctx, name="flow_field")

print(details)
# Shows: name, version, description, parameters, code, dependencies, etc.
```

---

## Example 5: Script Versioning and Updates

**Objective**: Iterate on a script while preserving functionality

### Initial Version

```python
save_script(
    ctx,
    name="circle_array",
    code="""
import bpy
import math

# Parameter: count
for i in range(count):
    angle = (i / count) * 2 * math.pi
    x = math.cos(angle) * 5
    y = math.sin(angle) * 5
    bpy.ops.mesh.primitive_cube_add(location=(x, y, 0))
""",
    params_schema={
        "count": {"type": "int", "default": 8, "min": 3, "max": 50}
    },
    description="Create a circular array of cubes"
)

# Version 1.0
```

### Update with Enhanced Features

```python
update_script(
    ctx,
    name="circle_array",
    code="""
import bpy
import math

# Parameters: count, radius, object_type
for i in range(count):
    angle = (i / count) * 2 * math.pi
    x = math.cos(angle) * radius
    y = math.sin(angle) * radius

    # Choose object type
    if object_type == "cube":
        bpy.ops.mesh.primitive_cube_add(location=(x, y, 0))
    elif object_type == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(location=(x, y, 0))
    elif object_type == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(location=(x, y, 0))
""",
    params_schema={
        "count": {"type": "int", "default": 8, "min": 3, "max": 50},
        "radius": {"type": "float", "default": 5.0, "min": 1.0, "max": 50.0},
        "object_type": {"type": "str", "default": "cube"}
    },
    description="Create a circular array of objects (cubes, spheres, or cylinders)"
)

# Version 1.1 (automatically incremented)
```

### View Version History

```python
details = get_script(ctx, name="circle_array")
print(f"Current version: {details['version']}")
print(f"Created: {details['created_at']}")
print(f"Updated: {details['updated_at']}")

# Output:
# Current version: 1.1
# Created: 2025-10-22 10:00:00
# Updated: 2025-10-22 11:30:00
```

---

## Example 6: Error Handling

**Objective**: Understand how errors are reported

### Parameter Validation Errors

```python
# Missing required parameter
try:
    execute_saved_script(ctx, name="flow_field", params={})
except Exception as e:
    print(f"Error: {e}")
    # Error: Parameter validation failed
    # Missing required parameter: line_width_mm

# Wrong type
try:
    execute_saved_script(ctx, name="flow_field", params={
        "line_width_mm": "not_a_number"
    })
except Exception as e:
    print(f"Error: {e}")
    # Error: Parameter 'line_width_mm' type mismatch
    # Expected: float, Got: str

# Out of range
try:
    execute_saved_script(ctx, name="flow_field", params={
        "line_width_mm": 5.0  # max is 1.0
    })
except Exception as e:
    print(f"Error: {e}")
    # Error: Parameter 'line_width_mm' exceeds maximum
    # Value 5.0 exceeds maximum 1.0
```

### Runtime Errors

```python
# Save a script with an error
save_script(
    ctx,
    name="buggy_script",
    code="""
import bpy
print(1 / 0)  # This will cause a ZeroDivisionError
"""
)

# Execute it
try:
    execute_saved_script(ctx, name="buggy_script")
except Exception as e:
    print(f"Execution Error: {e}")
    # Execution Error: division by zero
    # (includes full traceback in error details)
```

---

## Example 7: Best Practices

### Documenting Scripts

```python
save_script(
    ctx,
    name="well_documented",
    code="""
'''
Well-Documented Script Template

This script demonstrates best practices for writing reusable scripts
in the Script Management System.

Parameters (injected as globals):
- param1 (int): First parameter [range: 1-100]
- param2 (str): Second parameter
- param3 (bool): Enable feature X

Returns:
Creates a collection named "Output_<param2>" containing generated objects.

Notes:
- Ensure scene is in object mode before running
- Script will clear existing "Output_*" collections
'''

import bpy

# Validate environment
if bpy.context.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

# Parameter validation (defensive programming)
assert 1 <= param1 <= 100, "param1 must be in range [1, 100]"
assert isinstance(param2, str), "param2 must be a string"
assert isinstance(param3, bool), "param3 must be a boolean"

print(f"=== Well-Documented Script ===")
print(f"param1: {param1}")
print(f"param2: {param2}")
print(f"param3: {param3}")

# Implementation...
# (script logic here)

print("✓ Script completed successfully")
""",
    description="Template demonstrating documentation best practices",
    params_schema={
        "param1": {
            "type": "int",
            "default": 50,
            "min": 1,
            "max": 100,
            "description": "First parameter controlling feature A"
        },
        "param2": {
            "type": "str",
            "default": "default",
            "description": "Name identifier for output"
        },
        "param3": {
            "type": "bool",
            "default": False,
            "description": "Enable experimental feature X"
        }
    },
    category="utility",
    tags=["template", "documentation", "best-practices"],
    author="Claude"
)
```

### Performance Considerations

```python
save_script(
    ctx,
    name="optimized_generation",
    code="""
import bpy
import time

start_time = time.time()

print(f"Generating {count} objects...")

# Batch operations for better performance
objects_to_add = []

# Disable viewport updates during generation
bpy.context.view_layer.update()
bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)

# Generate objects
for i in range(count):
    # ... creation logic ...

    # Progress reporting every 100 iterations
    if (i + 1) % 100 == 0:
        elapsed = time.time() - start_time
        rate = (i + 1) / elapsed
        remaining = (count - i - 1) / rate
        print(f"  Progress: {i+1}/{count} ({rate:.1f}/sec, ~{remaining:.1f}s remaining)")

# Update viewport once at the end
bpy.context.view_layer.update()

total_time = time.time() - start_time
print(f"✓ Completed in {total_time:.2f}s ({count/total_time:.1f} objects/sec)")
""",
    params_schema={
        "count": {"type": "int", "default": 1000, "min": 1, "max": 10000}
    },
    description="Demonstrates performance optimization techniques",
    category="utility"
)
```

---

## Example 8: Workflow Integration

**Objective**: Integrate script management into a complete workflow

### Complete 3D Printing Workflow

```python
# 1. Generate base geometry
execute_saved_script(ctx, name="flow_field", params={
    "line_width_mm": 0.4,
    "seed_count": 1000,
    "random_seed": 42,
    "bounds_size": 100.0
})

# 2. Add a base plate (run custom code)
execute_blender_code(ctx, code="""
import bpy
bpy.ops.mesh.primitive_cube_add(
    size=100,
    location=(0, 0, -0.5)
)
cube = bpy.context.active_object
cube.scale.z = 0.01
cube.name = "Base_Plate"
""")

# 3. Apply transformations (using another saved script)
execute_saved_script(ctx, name="center_and_scale", params={
    "target_height_mm": 50.0
})

# 4. Export for 3D printing
execute_blender_code(ctx, code="""
import bpy
bpy.ops.export_mesh.stl(
    filepath="/tmp/flow_field_print.stl",
    use_selection=False,
    global_scale=1.0
)
print("✓ Exported to /tmp/flow_field_print.stl")
""")
```

---

## Common Patterns

### Pattern 1: Conditional Logic with Parameters

```python
code="""
if enable_feature_a:
    # Feature A implementation
    pass

if enable_feature_b:
    # Feature B implementation
    pass
"""

params_schema={
    "enable_feature_a": {"type": "bool", "default": True},
    "enable_feature_b": {"type": "bool", "default": False}
}
```

### Pattern 2: Collections for Organization

```python
code="""
import bpy

# Create or get collection
collection_name = f"Output_{generation_id}"
if collection_name in bpy.data.collections:
    collection = bpy.data.collections[collection_name]
else:
    collection = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(collection)

# Add objects to collection
for obj in generated_objects:
    collection.objects.link(obj)
"""
```

### Pattern 3: Progress Reporting

```python
code="""
total = count
for i in range(total):
    # ... work ...

    # Report every 10%
    if (i + 1) % (total // 10) == 0:
        percent = ((i + 1) / total) * 100
        print(f"  {percent:.0f}% complete...")
"""
```

---

## Troubleshooting

### Issue: Script not found after saving

**Cause**: Script name mismatch or not saved successfully

**Solution**:
```python
# List all scripts to see what exists
scripts = list_scripts(ctx)
print(scripts)

# Check if script exists before executing
try:
    get_script(ctx, name="my_script")
    print("Script exists")
except:
    print("Script not found")
```

### Issue: Parameters not being applied

**Cause**: Parameter names don't match schema

**Solution**:
```python
# Get script details to see exact parameter names
details = get_script(ctx, name="my_script")
print("Expected parameters:")
for param_name, param_schema in details['params_schema'].items():
    print(f"  - {param_name}: {param_schema}")
```

### Issue: Script executes but doesn't create expected objects

**Cause**: Script errors not being caught

**Solution**:
```python
# Add error handling to script
code="""
try:
    # Your code here
    pass
except Exception as e:
    import traceback
    print(f"ERROR: {e}")
    print(traceback.format_exc())
"""
```

---

## Next Steps

1. **Explore Examples**: Run the examples in this document
2. **Create Your Own**: Write custom scripts for your workflow
3. **Share**: Export scripts to share with others (Phase 2 feature)
4. **Optimize**: Profile and improve script performance
5. **Document**: Help others by documenting your scripts

---

**Happy Scripting!**
