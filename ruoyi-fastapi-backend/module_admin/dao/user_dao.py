from collections.abc import Sequence
from datetime import datetime, time
from typing import Any

from sqlalchemy import ColumnElement, and_, delete, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.dept_do import SysDept
from module_admin.entity.do.menu_do import SysMenu
from module_admin.entity.do.post_do import SysPost
from module_admin.entity.do.role_do import SysRole, SysRoleMenu
from module_admin.entity.do.user_do import SysUser, SysUserPost, SysUserRole
from module_admin.entity.vo.user_vo import (
    UserModel,
    UserPageQueryModel,
    UserPostModel,
    UserRoleModel,
    UserRolePageQueryModel,
    UserRoleQueryModel,
)
from utils.page_util import PageUtil


class UserDao:
    """
    用户管理模块数据库操作层
    """

    @classmethod
    async def get_user_basic_by_id(cls, db: AsyncSession, user_id: int) -> SysUser | None:
        """
        根据用户ID获取启用中的用户基础信息

        :param db: orm对象
        :param user_id: 用户ID
        :return: 用户基础信息对象
        """
        query_user_info = (
            (
                await db.execute(
                    select(SysUser).where(SysUser.user_id == user_id, SysUser.status == '0', SysUser.del_flag == '0')
                )
            )
            .scalars()
            .first()
        )

        return query_user_info

    @classmethod
    async def get_user_basic_list_by_ids(cls, db: AsyncSession, user_ids: list[int]) -> Sequence[SysUser]:
        """
        根据用户ID列表获取启用中的用户基础信息

        :param db: orm对象
        :param user_ids: 用户ID列表
        :return: 用户基础信息列表
        """
        if not user_ids:
            return []

        query_user_info = (
            (
                await db.execute(
                    select(SysUser).where(SysUser.user_id.in_(user_ids), SysUser.status == '0', SysUser.del_flag == '0')
                )
            )
            .scalars()
            .all()
        )

        return query_user_info

    @classmethod
    async def get_user_list_by_role_id(cls, db: AsyncSession, role_id: int) -> Sequence[SysUser]:
        """
        鏍规嵁瑙掕壊ID鑾峰彇鍚敤涓殑鐢ㄦ埛鍒楄〃

        :param db: orm瀵硅薄
        :param role_id: 瑙掕壊ID
        :return: 鐢ㄦ埛鍒楄〃
        """
        query_user_info = (
            (
                await db.execute(
                    select(SysUser)
                    .join(SysUserRole, SysUserRole.user_id == SysUser.user_id)
                    .where(
                        SysUserRole.role_id == role_id,
                        SysUser.status == '0',
                        SysUser.del_flag == '0',
                    )
                    .order_by(SysUser.user_id)
                    .distinct()
                )
            )
            .scalars()
            .all()
        )

        return query_user_info

    @classmethod
    async def get_active_user_basic_list(cls, db: AsyncSession) -> Sequence[SysUser]:
        """
        获取全部启用中的用户基础信息，用于允许发起人改派的审批节点候选池。

        :param db: orm对象
        :return: 启用中的用户列表
        """
        query_user_info = (
            (
                await db.execute(
                    select(SysUser)
                    .where(SysUser.status == '0', SysUser.del_flag == '0')
                    .order_by(SysUser.dept_id, SysUser.user_id)
                    .distinct()
                )
            )
            .scalars()
            .all()
        )

        return query_user_info

    @classmethod
    async def get_user_by_dept_and_display_name(
        cls, db: AsyncSession, dept_id: int, display_name: str
    ) -> SysUser | None:
        """
        根据部门和展示名称（昵称/账号）获取启用中的用户信息

        :param db: orm对象
        :param dept_id: 部门ID
        :param display_name: 展示名称
        :return: 用户信息对象
        """
        query_user_info = (
            (
                await db.execute(
                    select(SysUser)
                    .where(
                        SysUser.dept_id == dept_id,
                        SysUser.status == '0',
                        SysUser.del_flag == '0',
                        or_(SysUser.nick_name == display_name, SysUser.user_name == display_name),
                    )
                    .order_by(SysUser.user_id)
                )
            )
            .scalars()
            .first()
        )

        return query_user_info

    @classmethod
    async def get_user_by_display_name(cls, db: AsyncSession, display_name: str) -> SysUser | None:
        """
        根据展示名称（昵称/账号）获取启用中的用户信息

        :param db: orm对象
        :param display_name: 展示名称
        :return: 用户信息对象
        """
        query_user_info = (
            (
                await db.execute(
                    select(SysUser)
                    .where(
                        SysUser.status == '0',
                        SysUser.del_flag == '0',
                        or_(SysUser.nick_name == display_name, SysUser.user_name == display_name),
                    )
                    .order_by(SysUser.user_id)
                )
            )
            .scalars()
            .first()
        )

        return query_user_info

    @classmethod
    async def get_user_by_name(cls, db: AsyncSession, user_name: str) -> SysUser | None:
        """
        根据用户名获取用户信息

        :param db: orm对象
        :param user_name: 用户名
        :return: 当前用户名的用户信息对象
        """
        query_user_info = (
            (
                await db.execute(
                    select(SysUser)
                    .where(SysUser.status == '0', SysUser.del_flag == '0', SysUser.user_name == user_name)
                    .order_by(desc(SysUser.create_time))
                    .distinct()
                )
            )
            .scalars()
            .first()
        )

        return query_user_info

    @classmethod
    async def get_user_by_info(cls, db: AsyncSession, user: UserModel) -> SysUser | None:
        """
        根据用户参数获取用户信息

        :param db: orm对象
        :param user: 用户参数
        :return: 当前用户参数的用户信息对象
        """
        query_user_info = (
            (
                await db.execute(
                    select(SysUser)
                    .where(
                        SysUser.del_flag == '0',
                        SysUser.user_name == user.user_name if user.user_name else True,
                        SysUser.phonenumber == user.phonenumber if user.phonenumber else True,
                        SysUser.email == user.email if user.email else True,
                    )
                    .order_by(desc(SysUser.create_time))
                    .distinct()
                )
            )
            .scalars()
            .first()
        )

        return query_user_info

    @classmethod
    async def get_user_by_id(cls, db: AsyncSession, user_id: int) -> dict[str, Any]:
        """
        根据user_id获取用户信息

        :param db: orm对象
        :param user_id: 用户id
        :return: 当前user_id的用户信息对象
        """
        query_user_basic_info = (
            (
                await db.execute(
                    select(SysUser)
                    .where(SysUser.status == '0', SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .distinct()
                )
            )
            .scalars()
            .first()
        )
        query_user_dept_info = (
            (
                await db.execute(
                    select(SysDept)
                    .select_from(SysUser)
                    .where(SysUser.status == '0', SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .join(
                        SysDept,
                        and_(SysUser.dept_id == SysDept.dept_id, SysDept.status == '0', SysDept.del_flag == '0'),
                    )
                    .distinct()
                )
            )
            .scalars()
            .first()
        )
        query_user_role_info = (
            (
                await db.execute(
                    select(SysRole)
                    .select_from(SysUser)
                    .where(SysUser.status == '0', SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .join(SysUserRole, SysUser.user_id == SysUserRole.user_id, isouter=True)
                    .join(
                        SysRole,
                        and_(SysUserRole.role_id == SysRole.role_id, SysRole.status == '0', SysRole.del_flag == '0'),
                    )
                    .distinct()
                )
            )
            .scalars()
            .all()
        )
        query_user_post_info = (
            (
                await db.execute(
                    select(SysPost)
                    .select_from(SysUser)
                    .where(SysUser.status == '0', SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .join(SysUserPost, SysUser.user_id == SysUserPost.user_id, isouter=True)
                    .join(SysPost, and_(SysUserPost.post_id == SysPost.post_id, SysPost.status == '0'))
                    .distinct()
                )
            )
            .scalars()
            .all()
        )
        role_id_list = [item.role_id for item in query_user_role_info]
        if 1 in role_id_list:
            query_user_menu_info = (
                (await db.execute(select(SysMenu).where(SysMenu.status == '0').distinct())).scalars().all()
            )
        else:
            query_user_menu_info = (
                (
                    await db.execute(
                        select(SysMenu)
                        .select_from(SysUser)
                        .where(SysUser.status == '0', SysUser.del_flag == '0', SysUser.user_id == user_id)
                        .join(SysUserRole, SysUser.user_id == SysUserRole.user_id, isouter=True)
                        .join(
                            SysRole,
                            and_(
                                SysUserRole.role_id == SysRole.role_id, SysRole.status == '0', SysRole.del_flag == '0'
                            ),
                            isouter=True,
                        )
                        .join(SysRoleMenu, SysRole.role_id == SysRoleMenu.role_id, isouter=True)
                        .join(SysMenu, and_(SysRoleMenu.menu_id == SysMenu.menu_id, SysMenu.status == '0'))
                        .order_by(SysMenu.order_num)
                        .distinct()
                    )
                )
                .scalars()
                .all()
            )

        results = {
            'user_basic_info': query_user_basic_info,
            'user_dept_info': query_user_dept_info,
            'user_role_info': query_user_role_info,
            'user_post_info': query_user_post_info,
            'user_menu_info': query_user_menu_info,
        }

        return results

    @classmethod
    async def get_user_detail_by_id(cls, db: AsyncSession, user_id: int) -> dict[str, Any]:
        """
        根据user_id获取用户详细信息

        :param db: orm对象
        :param user_id: 用户id
        :return: 当前user_id的用户信息对象
        """
        query_user_basic_info = (
            (await db.execute(select(SysUser).where(SysUser.del_flag == '0', SysUser.user_id == user_id).distinct()))
            .scalars()
            .first()
        )
        query_user_dept_info = (
            (
                await db.execute(
                    select(SysDept)
                    .select_from(SysUser)
                    .where(SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .join(
                        SysDept,
                        and_(SysUser.dept_id == SysDept.dept_id, SysDept.status == '0', SysDept.del_flag == '0'),
                    )
                    .distinct()
                )
            )
            .scalars()
            .first()
        )
        query_user_role_info = (
            (
                await db.execute(
                    select(SysRole)
                    .select_from(SysUser)
                    .where(SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .join(SysUserRole, SysUser.user_id == SysUserRole.user_id, isouter=True)
                    .join(
                        SysRole,
                        and_(SysUserRole.role_id == SysRole.role_id, SysRole.status == '0', SysRole.del_flag == '0'),
                    )
                    .distinct()
                )
            )
            .scalars()
            .all()
        )
        query_user_post_info = (
            (
                await db.execute(
                    select(SysPost)
                    .select_from(SysUser)
                    .where(SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .join(SysUserPost, SysUser.user_id == SysUserPost.user_id, isouter=True)
                    .join(SysPost, and_(SysUserPost.post_id == SysPost.post_id, SysPost.status == '0'))
                    .distinct()
                )
            )
            .scalars()
            .all()
        )
        query_user_menu_info = (
            (
                await db.execute(
                    select(SysMenu)
                    .select_from(SysUser)
                    .where(SysUser.del_flag == '0', SysUser.user_id == user_id)
                    .join(SysUserRole, SysUser.user_id == SysUserRole.user_id, isouter=True)
                    .join(
                        SysRole,
                        and_(SysUserRole.role_id == SysRole.role_id, SysRole.status == '0', SysRole.del_flag == '0'),
                        isouter=True,
                    )
                    .join(SysRoleMenu, SysRole.role_id == SysRoleMenu.role_id, isouter=True)
                    .join(SysMenu, and_(SysRoleMenu.menu_id == SysMenu.menu_id, SysMenu.status == '0'))
                    .distinct()
                )
            )
            .scalars()
            .all()
        )
        results = {
            'user_basic_info': query_user_basic_info,
            'user_dept_info': query_user_dept_info,
            'user_role_info': query_user_role_info,
            'user_post_info': query_user_post_info,
            'user_menu_info': query_user_menu_info,
        }

        return results

    @classmethod
    async def get_user_list(
        cls, db: AsyncSession, query_object: UserPageQueryModel, data_scope_sql: ColumnElement, is_page: bool = False
    ) -> PageModel | list[list[dict[str, Any]]]:
        """
        根据查询参数获取用户列表信息

        :param db: orm对象
        :param query_object: 查询参数对象
        :param data_scope_sql: 数据权限对应的查询sql语句
        :param is_page: 是否开启分页
        :return: 用户列表信息对象
        """
        query = (
            select(SysUser, SysDept)
            .where(
                SysUser.del_flag == '0',
                or_(
                    SysUser.dept_id == query_object.dept_id,
                    SysUser.dept_id.in_(
                        select(SysDept.dept_id).where(func.find_in_set(query_object.dept_id, SysDept.ancestors))
                    ),
                )
                if query_object.dept_id
                else True,
                SysUser.user_id == query_object.user_id if query_object.user_id is not None else True,
                SysUser.user_name.like(f'%{query_object.user_name}%') if query_object.user_name else True,
                SysUser.nick_name.like(f'%{query_object.nick_name}%') if query_object.nick_name else True,
                SysUser.email.like(f'%{query_object.email}%') if query_object.email else True,
                SysUser.phonenumber.like(f'%{query_object.phonenumber}%') if query_object.phonenumber else True,
                SysUser.status == query_object.status if query_object.status else True,
                SysUser.sex == query_object.sex if query_object.sex else True,
                SysUser.create_time.between(
                    datetime.combine(datetime.strptime(query_object.begin_time, '%Y-%m-%d'), time(00, 00, 00)),
                    datetime.combine(datetime.strptime(query_object.end_time, '%Y-%m-%d'), time(23, 59, 59)),
                )
                if query_object.begin_time and query_object.end_time
                else True,
                data_scope_sql,
            )
            .join(
                SysDept,
                and_(SysUser.dept_id == SysDept.dept_id, SysDept.status == '0', SysDept.del_flag == '0'),
                isouter=True,
            )
            .order_by(SysUser.user_id)
            .distinct()
        )
        user_list: PageModel | list[list[dict[str, Any]]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )

        return user_list

    @classmethod
    async def get_user_role_post_group_map(cls, db: AsyncSession, user_ids: list[int]) -> dict[int, dict[str, str]]:
        """
        获取用户列表行需要展示的角色/岗位名称聚合。

        :param db: orm对象
        :param user_ids: 用户ID列表
        :return: user_id -> {role_group, post_group}
        """
        if not user_ids:
            return {}

        result: dict[int, dict[str, str]] = {
            int(user_id): {'role_group': '', 'post_group': ''} for user_id in user_ids if user_id is not None
        }

        role_rows = (
            await db.execute(
                select(SysUserRole.user_id, SysRole.role_name)
                .join(SysRole, SysRole.role_id == SysUserRole.role_id)
                .where(SysUserRole.user_id.in_(user_ids), SysRole.del_flag == '0')
                .order_by(SysUserRole.user_id, SysRole.role_sort, SysRole.role_id)
            )
        ).all()
        for user_id, role_name in role_rows:
            if role_name:
                group = result.setdefault(int(user_id), {'role_group': '', 'post_group': ''})
                group['role_group'] = ','.join([item for item in [group['role_group'], role_name] if item])

        post_rows = (
            await db.execute(
                select(SysUserPost.user_id, SysPost.post_name)
                .join(SysPost, SysPost.post_id == SysUserPost.post_id)
                .where(SysUserPost.user_id.in_(user_ids), SysPost.status == '0')
                .order_by(SysUserPost.user_id, SysPost.post_sort, SysPost.post_id)
            )
        ).all()
        for user_id, post_name in post_rows:
            if post_name:
                group = result.setdefault(int(user_id), {'role_group': '', 'post_group': ''})
                group['post_group'] = ','.join([item for item in [group['post_group'], post_name] if item])

        return result

    @classmethod
    async def add_user_dao(cls, db: AsyncSession, user: UserModel) -> SysUser:
        """
        新增用户数据库操作

        :param db: orm对象
        :param user: 用户对象
        :return: 新增校验结果
        """
        db_user = SysUser(**user.model_dump(exclude={'admin'}))
        db.add(db_user)
        await db.flush()

        return db_user

    @classmethod
    async def edit_user_dao(cls, db: AsyncSession, user: dict) -> None:
        """
        编辑用户数据库操作

        :param db: orm对象
        :param user: 需要更新的用户字典
        :return: 编辑校验结果
        """
        await db.execute(update(SysUser), [user])

    @classmethod
    async def delete_user_dao(
        cls, db: AsyncSession, user_id: int, update_by: str | None = None, update_time: datetime | None = None
    ) -> None:
        """
        删除用户数据库操作

        :param db: orm对象
        :param user_id: 用户ID
        :param update_by: 更新者
        :param update_time: 更新时间
        :return:
        """
        await db.execute(
            update(SysUser)
            .where(SysUser.user_id == user_id)
            .values(del_flag='2', update_by=update_by, update_time=update_time)
        )

    @classmethod
    async def get_user_role_allocated_list_by_user_id(
        cls, db: AsyncSession, query_object: UserRoleQueryModel
    ) -> Sequence[SysRole]:
        """
        根据用户id获取用户已分配的角色列表信息数据库操作

        :param db: orm对象
        :param query_object: 用户角色查询对象
        :return: 用户已分配的角色列表信息
        """
        allocated_role_list = (
            (
                await db.execute(
                    select(SysRole)
                    .where(
                        SysRole.del_flag == '0',
                        SysRole.role_id != 1,
                        SysRole.role_name == query_object.role_name if query_object.role_name else True,
                        SysRole.role_key == query_object.role_key if query_object.role_key else True,
                        SysRole.role_id.in_(
                            select(SysUserRole.role_id).where(SysUserRole.user_id == query_object.user_id)
                        ),
                    )
                    .distinct()
                )
            )
            .scalars()
            .all()
        )

        return allocated_role_list

    @classmethod
    async def get_user_role_allocated_list_by_role_id(
        cls,
        db: AsyncSession,
        query_object: UserRolePageQueryModel,
        data_scope_sql: ColumnElement,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据角色id获取已分配的用户列表信息

        :param db: orm对象
        :param query_object: 用户角色查询对象
        :param data_scope_sql: 数据权限对应的查询sql语句
        :param is_page: 是否开启分页
        :return: 角色已分配的用户列表信息
        """
        query = (
            select(SysUser)
            .join(SysDept, SysDept.dept_id == SysUser.dept_id, isouter=True)
            .join(SysUserRole, SysUserRole.user_id == SysUser.user_id, isouter=True)
            .join(SysRole, SysRole.role_id == SysUserRole.role_id, isouter=True)
            .where(
                SysUser.del_flag == '0',
                SysUser.user_name == query_object.user_name if query_object.user_name else True,
                SysUser.phonenumber == query_object.phonenumber if query_object.phonenumber else True,
                SysRole.role_id == query_object.role_id,
                data_scope_sql,
            )
            .distinct()
        )
        allocated_user_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )

        return allocated_user_list

    @classmethod
    async def get_user_role_unallocated_list_by_role_id(
        cls,
        db: AsyncSession,
        query_object: UserRolePageQueryModel,
        data_scope_sql: ColumnElement,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据角色id获取未分配的用户列表信息

        :param db: orm对象
        :param query_object: 用户角色查询对象
        :param data_scope_sql: 数据权限对应的查询sql语句
        :param is_page: 是否开启分页
        :return: 角色未分配的用户列表信息
        """
        query = (
            select(SysUser)
            .join(SysDept, SysDept.dept_id == SysUser.dept_id, isouter=True)
            .join(SysUserRole, SysUserRole.user_id == SysUser.user_id, isouter=True)
            .join(SysRole, SysRole.role_id == SysUserRole.role_id, isouter=True)
            .where(
                SysUser.del_flag == '0',
                SysUser.user_name == query_object.user_name if query_object.user_name else True,
                SysUser.phonenumber == query_object.phonenumber if query_object.phonenumber else True,
                or_(SysRole.role_id != query_object.role_id, SysRole.role_id.is_(None)),
                ~SysUser.user_id.in_(
                    select(SysUser.user_id)
                    .select_from(SysUser)
                    .join(
                        SysUserRole,
                        and_(SysUserRole.user_id == SysUser.user_id, SysUserRole.role_id == query_object.role_id),
                    )
                ),
                data_scope_sql,
            )
            .distinct()
        )
        unallocated_user_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )

        return unallocated_user_list

    @classmethod
    async def add_user_role_dao(cls, db: AsyncSession, user_role: UserRoleModel) -> None:
        """
        新增用户角色关联信息数据库操作

        :param db: orm对象
        :param user_role: 用户角色关联对象
        :return:
        """
        db_user_role = SysUserRole(**user_role.model_dump())
        db.add(db_user_role)

    @classmethod
    async def delete_user_role_dao(cls, db: AsyncSession, user_role: UserRoleModel) -> None:
        """
        删除用户角色关联信息数据库操作

        :param db: orm对象
        :param user_role: 用户角色关联对象
        :return:
        """
        await db.execute(delete(SysUserRole).where(SysUserRole.user_id.in_([user_role.user_id])))

    @classmethod
    async def delete_user_role_by_user_and_role_dao(cls, db: AsyncSession, user_role: UserRoleModel) -> None:
        """
        根据用户id及角色id删除用户角色关联信息数据库操作

        :param db: orm对象
        :param user_role: 用户角色关联对象
        :return:
        """
        await db.execute(
            delete(SysUserRole).where(
                SysUserRole.user_id == user_role.user_id if user_role.user_id else True,
                SysUserRole.role_id == user_role.role_id if user_role.role_id else True,
            )
        )

    @classmethod
    async def get_user_role_detail(cls, db: AsyncSession, user_role: UserRoleModel) -> SysUserRole | None:
        """
        根据用户角色关联获取用户角色关联详细信息

        :param db: orm对象
        :param user_role: 用户角色关联对象
        :return: 用户角色关联信息
        """
        user_role_info = (
            (
                await db.execute(
                    select(SysUserRole)
                    .where(SysUserRole.user_id == user_role.user_id, SysUserRole.role_id == user_role.role_id)
                    .distinct()
                )
            )
            .scalars()
            .first()
        )

        return user_role_info

    @classmethod
    async def add_user_post_dao(cls, db: AsyncSession, user_post: UserPostModel) -> None:
        """
        新增用户岗位关联信息数据库操作

        :param db: orm对象
        :param user_post: 用户岗位关联对象
        :return:
        """
        db_user_post = SysUserPost(**user_post.model_dump())
        db.add(db_user_post)

    @classmethod
    async def delete_user_post_dao(cls, db: AsyncSession, user_post: UserPostModel) -> None:
        """
        删除用户岗位关联信息数据库操作

        :param db: orm对象
        :param user_post: 用户岗位关联对象
        :return:
        """
        await db.execute(delete(SysUserPost).where(SysUserPost.user_id.in_([user_post.user_id])))

    @classmethod
    async def get_user_dept_info(cls, db: AsyncSession, dept_id: int) -> SysDept | None:
        dept_basic_info = (
            (
                await db.execute(
                    select(SysDept).where(SysDept.dept_id == dept_id, SysDept.status == '0', SysDept.del_flag == '0')
                )
            )
            .scalars()
            .first()
        )
        return dept_basic_info
