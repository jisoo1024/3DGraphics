"""Keep the translucent luminous warp outside opaque scenery batches."""
def portal_instance(kit,pos):
    instance=kit.instance('Portal',pos)
    instance.opacity=.99
    instance.emission=2.0
    instance.casts_shadow=False
    return instance
