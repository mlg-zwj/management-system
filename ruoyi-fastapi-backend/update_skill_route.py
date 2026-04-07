import asyncio
from config.get_db import get_db, async_engine
from module_admin.entity.do.menu_do import SysMenu
from sqlalchemy import select, update

async def run():
    async for db in get_db():
        query = update(SysMenu).where(SysMenu.menu_id == 121).values(route_name='MasterSkill')
        await db.execute(query)
        await db.commit()
        print('Updated successfully')
        break

if __name__ == '__main__':
    asyncio.run(run())
