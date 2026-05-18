from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_ai.entity.do.ai_skill_tool_do import AiSkillTool


class AiSkillToolDao:
    @classmethod
    async def get_skill_tool_configs(cls, db: AsyncSession, skill_code: str) -> list[AiSkillTool]:
        return list(
            (
                await db.execute(
                    select(AiSkillTool).where(AiSkillTool.skill_code == skill_code)
                )
            ).scalars().all()
        )

    @classmethod
    async def get_skill_tool_config(cls, db: AsyncSession, skill_code: str, tool_code: str) -> AiSkillTool | None:
        return (
            await db.execute(
                select(AiSkillTool).where(
                    AiSkillTool.skill_code == skill_code,
                    AiSkillTool.tool_code == tool_code,
                )
            )
        ).scalars().first()

    @classmethod
    async def add_skill_tool_config(cls, db: AsyncSession, config: AiSkillTool) -> AiSkillTool:
        db.add(config)
        await db.flush()
        return config

    @classmethod
    async def delete_skill_tool_configs(cls, db: AsyncSession, skill_code: str) -> None:
        await db.execute(delete(AiSkillTool).where(AiSkillTool.skill_code == skill_code))
