"""
Flow Field Generator - Example Script for Script Management System

This example demonstrates a complete parametric generative art script
designed for 3D printing with FDM printers.

Parameters (injected as globals):
- line_width_mm: float (0.2-1.0) - Extrusion width matching nozzle diameter
- seed_count: int (100-5000) - Number of flow line seeds
- field_scale: float (0.1-5.0) - Noise field scale factor
- random_seed: int - Seed for random number generator (reproducibility)
- bounds_size: float (10.0-200.0) - Size of generation bounds in mm
"""

import bpy
import mathutils
import random
import math

# Access injected parameters (these will be provided by the script execution system)
# If running standalone for testing, uncomment defaults:
# line_width_mm = 0.4
# seed_count = 800
# field_scale = 1.0
# random_seed = 42
# bounds_size = 100.0

def noise_2d(x, y, seed=0):
    """Simple 2D Perlin-like noise function"""
    # Simple hash-based noise for demonstration
    # In production, you might use mathutils.noise or numpy
    hash_val = (x * 374761393 + y * 668265263 + seed * 1911520717)
    hash_val = (hash_val ^ (hash_val >> 13)) * 1274126177
    return ((hash_val ^ (hash_val >> 16)) & 0xFFFFFFFF) / 0xFFFFFFFF


def get_flow_direction(x, y, scale, seed):
    """Calculate flow direction at a point using noise"""
    noise_x = noise_2d(x * scale, y * scale, seed)
    noise_y = noise_2d(x * scale + 100, y * scale + 100, seed)

    # Convert noise to angle
    angle = (noise_x * 2 - 1) * math.pi * 2

    # Return unit vector
    return mathutils.Vector((math.cos(angle), math.sin(angle), 0))


def create_flow_line(start_pos, max_length=50.0, step_size=0.5):
    """Create a single flow line following the vector field"""
    points = [start_pos.copy()]
    current_pos = start_pos.copy()

    for i in range(int(max_length / step_size)):
        # Get flow direction at current position
        direction = get_flow_direction(
            current_pos.x,
            current_pos.y,
            field_scale * 0.1,
            random_seed
        )

        # Move along direction
        current_pos += direction * step_size
        points.append(current_pos.copy())

        # Stop if out of bounds
        if abs(current_pos.x) > bounds_size / 2 or abs(current_pos.y) > bounds_size / 2:
            break

    return points


def create_curve_from_points(points, name, width):
    """Create a Blender curve object from a list of points"""
    # Create curve data
    curve_data = bpy.data.curves.new(name=name, type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = width / 2  # Radius is half the width
    curve_data.bevel_resolution = 4
    curve_data.fill_mode = 'FULL'

    # Create spline
    spline = curve_data.splines.new('POLY')
    spline.points.add(len(points) - 1)

    # Set points
    for i, point in enumerate(points):
        spline.points[i].co = (point.x, point.y, point.z, 1)

    # Create object
    curve_obj = bpy.data.objects.new(name, curve_data)

    return curve_obj


def generate_flow_field():
    """Main generation function"""
    print(f"=== Flow Field Generator ===")
    print(f"Parameters:")
    print(f"  Line width: {line_width_mm}mm")
    print(f"  Seed count: {seed_count}")
    print(f"  Field scale: {field_scale}")
    print(f"  Random seed: {random_seed}")
    print(f"  Bounds: {bounds_size}mm")
    print()

    # Set random seed for reproducibility
    random.seed(random_seed)

    # Create collection for organization
    collection_name = f"FlowField_{random_seed}"
    if collection_name in bpy.data.collections:
        collection = bpy.data.collections[collection_name]
        # Clear existing objects
        for obj in collection.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    else:
        collection = bpy.data.collections.new(collection_name)
        bpy.context.scene.collection.children.link(collection)

    print(f"Generating {seed_count} flow lines...")

    total_length = 0.0
    curves_created = 0

    # Generate seed points
    for i in range(seed_count):
        # Random starting position within bounds
        start_x = random.uniform(-bounds_size / 2, bounds_size / 2)
        start_y = random.uniform(-bounds_size / 2, bounds_size / 2)
        start_pos = mathutils.Vector((start_x, start_y, 0))

        # Generate flow line
        points = create_flow_line(start_pos)

        # Only create curve if we have enough points
        if len(points) > 2:
            curve_name = f"FlowLine_{i:04d}"
            curve_obj = create_curve_from_points(points, curve_name, line_width_mm)

            # Link to collection
            collection.objects.link(curve_obj)
            curves_created += 1

            # Calculate line length
            line_length = sum(
                (points[j] - points[j-1]).length
                for j in range(1, len(points))
            )
            total_length += line_length

        # Progress indicator
        if (i + 1) % 100 == 0:
            print(f"  Progress: {i + 1}/{seed_count} ({(i + 1) / seed_count * 100:.1f}%)")

    print()
    print(f"=== Generation Complete ===")
    print(f"Curves created: {curves_created}")
    print(f"Total line length: {total_length / 1000:.2f} meters")

    # Estimate print time (rough calculation)
    # Assuming 50mm/s print speed and 1.75mm filament
    print_speed_mm_s = 50
    print_time_seconds = total_length / print_speed_mm_s
    hours = int(print_time_seconds // 3600)
    minutes = int((print_time_seconds % 3600) // 60)

    print(f"Estimated print time: {hours}h {minutes}m (at {print_speed_mm_s}mm/s)")

    # Estimate filament usage
    # Volume = line_length * cross_section_area
    # cross_section_area = π * (line_width_mm / 2)²
    cross_section_mm2 = math.pi * (line_width_mm / 2) ** 2
    volume_mm3 = total_length * cross_section_mm2

    # Convert to grams (PLA density ≈ 1.24 g/cm³)
    volume_cm3 = volume_mm3 / 1000
    weight_grams = volume_cm3 * 1.24

    print(f"Estimated filament: {weight_grams:.1f}g")

    return collection


# Execute the generator
if __name__ == "__main__":
    collection = generate_flow_field()
    print()
    print(f"✓ Flow field generated in collection: {collection.name}")
