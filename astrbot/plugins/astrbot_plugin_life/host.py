"""Session resolution shared by the panel, probes and autonomous wakes."""
def options(context, current=''):
    try:
        cfg=context.get_config() or {}
    except Exception:
        cfg={}
    platforms={str(x['id']):str(x.get('type') or 'aiocqhttp') for x in cfg.get('platform',[]) if x.get('id') and x.get('enable',True)}
    platforms=platforms or {'default':'aiocqhttp'}
    rows=[]
    for raw in cfg.get('admins_id',[]):
        aid=str(raw).strip()
        if not aid:continue
        for platform,kind in platforms.items():
            umo=f'{platform}:FriendMessage:{aid}'
            rows.append(dict(id=aid,umo=umo,platform=kind,current=umo==current))
    return rows


def identity(context, umo=''):
    rows=options(context,umo)
    choice=next((r for r in rows if r['current']),None)
    if not umo and rows:choice=rows[0]
    if choice:return choice['umo'],choice['id'],choice['platform']
    return umo,(umo.split(':',2)[-1] if umo else 'life-solo'),'aiocqhttp'


async def persona(context, config, umo):
    manager=context.persona_manager
    if config.get('solo_persona'):
        return manager.get_persona_v3_by_id(config['solo_persona'])
    if umo and hasattr(manager,'resolve_selected_persona'):
        conv_mgr=getattr(context,'conversation_manager',None)
        conversation=None
        if conv_mgr:
            cid=await conv_mgr.get_curr_conversation_id(umo)
            if cid:conversation=await conv_mgr.get_conversation(umo,cid)
        _,row,_,_=await manager.resolve_selected_persona(umo=umo,
            conversation_persona_id=getattr(conversation,'persona_id',None),platform_name=identity(context,umo)[2])
        if row:return row
    return await manager.get_default_persona_v3(umo)
