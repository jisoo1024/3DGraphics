"""Read-only final inspection through Blender MCP."""
import json
import bpy

obj = bpy.data.objects['Platform_Single']
mesh = obj.data
triangles = [tuple(sorted(p.vertices)) for p in mesh.polygons]
print(json.dumps({
    'objects': [{'name':o.name,'type':o.type} for o in bpy.context.scene.objects],
    'model':obj.name,
    'vertices':len(mesh.vertices),
    'triangles':len(mesh.polygons),
    'all_triangles':all(len(p.vertices)==3 for p in mesh.polygons),
    'duplicate_faces':len(triangles)-len(set(triangles)),
    'duplicate_vertices':len(mesh.vertices)-len(set(tuple(v.co) for v in mesh.vertices)),
    'flat_shaded':all(not p.use_smooth for p in mesh.polygons),
    'origin':list(obj.location),'rotation':list(obj.rotation_euler),'scale':list(obj.scale),
    'saved_file':bpy.data.filepath,
}))
