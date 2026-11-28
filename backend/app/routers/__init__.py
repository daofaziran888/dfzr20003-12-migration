"""业务路由汇总：所有模块共用一套资源路由，由领域服务完成分派。"""
from __future__ import annotations

from app.routers import resource, cross_module, rights_publication

# Register fixed /api/cross paths before /api/{module}/{entry_id}.
ROUTERS = [
    cross_module.router,
    rights_publication.legacy_router,
    rights_publication.router,
    resource.router,
]
