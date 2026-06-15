-- 加工商待办：铃铛已读标记（点击铃铛后清零角标，新待办仍会计入）
ALTER TABLE entrust_supplier_todos
    ADD COLUMN IF NOT EXISTS bell_seen BOOLEAN NOT NULL DEFAULT FALSE;

COMMENT ON COLUMN entrust_supplier_todos.bell_seen IS '铃铛已读（点击铃铛后标记，新待办仍为未读）';
