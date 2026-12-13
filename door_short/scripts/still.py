import bpy,sys
sc=bpy.context.scene; sc.render.resolution_percentage=50; sc.cycles.samples=8
for f in map(int,sys.argv[sys.argv.index('--')+1:]):
    sc.frame_set(f); sc.render.filepath=f'/tmp/claude-0/s/363767133603/scratchpad/st_{f:03d}.png'; bpy.ops.render.render(write_still=True)
