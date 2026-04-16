# MinIO 与 PostgreSQL 关键信息速查

**日期**: 2026-04-14  
**项目**: qiyin-NCAgent  
**状态**: ✅ 当前生产配置

---

## 一、MinIO 对象存储

### 1.1 连接配置

| 配置项 | 环境变量 | 默认值 |
|--------|----------|--------|
| API 地址 | `MINIO_ENDPOINT` | `localhost:9000` |
| 管理控制台 | — | `http://localhost:9001` |
| 用户名 | `MINIO_ROOT_USER` | `minioadmin` |
| 密码 | `MINIO_ROOT_PASSWORD` | `minioadmin123` |
| 存储桶 | `MINIO_BUCKET` | `nc-archives` |
| SSL | `MINIO_SECURE` | `false` |

### 1.2 对象键命名规则

```
{模号名称}/{文件类型}/{相对路径/文件名}
```

**示例**：`W830/NC_Code/W830-01_FINISH.nc`

### 1.3 客户端 API（`utils/files/minio_client.py`）

| 方法 | 签名 | 说明 |
|------|------|------|
| 获取实例 | `MinIOClient.get_instance()` | 单例，首次调用自动初始化并创建 Bucket |
| 上传 | `upload_file(object_name, file_path) → str` | 返回 object_name |
| 下载 | `download_file(object_name, file_path)` | 下载到本地路径 |
| 临时链接 | `get_presigned_url(object_name, expires_hours=1) → str` | 默认 1 小时有效 |
| 前缀删除 | `delete_prefix(prefix)` | 删除该前缀下所有对象 |
| 列表 | `list_objects(prefix) → List[str]` | 列出前缀下所有对象名 |

---

## 二、PostgreSQL 数据库

### 2.1 连接配置

| 配置项 | 值 |
|--------|-----|
| 连接串 | `postgresql://kevin:123456@localhost:5433/postgres?sslmode=disable` |
| 镜像 | `pgvector/pgvector:pg15` |
| 容器名 | `qiyin-postgres` |
| 宿主端口 | `5433` → 容器 `5432` |
| 数据卷 | `postgresql_pgdata`（external） |

### 2.2 表结构总览

共 **9 张表**，分为 4 组：

| 分组 | 表名 | 用途 |
|------|------|------|
| 用户与认证 | `users` | 用户账号 |
| 用户与认证 | `user_settings` | 用户偏好配置 |
| 对话 | `chat_messages` | 聊天历史记录 |
| 工艺参数 | `drill` | 钻刀参数库 |
| 工艺参数 | `knife` | 铣刀参数库 |
| 工艺参数 | `prt_craft_history` | PRT 工艺历史（假学习） |
| 归档（三表） | `archive_projects` | 模号表 |
| 归档（三表） | `archive_saves` | 保存记录表 |
| 归档（三表） | `archive_files` | 文件映射表 |

---

### 2.3 各表字段详情

#### 📋 `users` — 用户账号

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | 自增主键 |
| 用户名 | TEXT | NOT NULL | — |
| 手机号 | TEXT | NOT NULL | — |
| 密码哈希 | TEXT | NOT NULL | — |
| 角色 | TEXT | DEFAULT `'user'` | `user` / `admin` |
| 是否启用 | BOOLEAN | DEFAULT `true` | — |
| 创建时间 | TIMESTAMP | DEFAULT NOW | — |
| 更新时间 | TIMESTAMP | DEFAULT NOW | — |

---

#### 📋 `user_settings` — 用户偏好

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| user_id | VARCHAR(50) | UNIQUE, NOT NULL | 关联用户 |
| quick_actions | JSONB | DEFAULT `'[]'` | 快捷操作列表 |
| preferences | JSONB | DEFAULT `'{}'` | 偏好设置 |
| process_blocks | JSONB | DEFAULT `'[]'` | 工艺块配置 |
| created_at | TIMESTAMP | DEFAULT NOW | — |
| updated_at | TIMESTAMP | DEFAULT NOW | — |

**索引**: `idx_user_settings_user_id (user_id)`

---

#### 📋 `chat_messages` — 聊天记录

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| user_id | TEXT | NOT NULL | — |
| session_id | TEXT | NOT NULL | 会话标识 |
| message_type | TEXT | NOT NULL | `user` / `assistant` |
| content | TEXT | — | 消息正文 |
| segments | JSONB | DEFAULT NULL | 结构化消息段 |
| attachments | JSONB | — | 附件信息 |
| content_hash | TEXT | — | 内容哈希（去重） |
| timestamp | TIMESTAMP | DEFAULT NOW | — |

**唯一约束**: `uq_chat_messages_content (user_id, session_id, message_type, content_hash)`

---

#### 📋 `prt_craft_history` — PRT 工艺历史

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| user_id | VARCHAR(50) | NOT NULL | — |
| source_file_hash | VARCHAR(64) | NOT NULL | 原始 PRT 文件哈希 |
| part_name | VARCHAR(255) | NOT NULL | 拆分后零件名（如 U2-01） |
| craft_params | JSONB | NOT NULL | 工艺参数 JSON |
| created_at | TIMESTAMP | DEFAULT NOW | — |
| updated_at | TIMESTAMP | DEFAULT NOW | — |

**唯一约束**: `(user_id, source_file_hash, part_name)`  
**索引**: `idx_prt_craft_history_lookup (user_id, source_file_hash)`

---

#### 📋 `drill` — 钻刀参数库

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| 材质 | TEXT | NOT NULL | 加工材质 |
| 转速 | DOUBLE PRECISION | — | rpm |
| step | DOUBLE PRECISION | — | 步进量 |
| 钻孔模式 | TEXT | NOT NULL | 如 啄钻 / 断屑 |
| 直径 | DOUBLE PRECISION | — | mm |
| 钻头名 | TEXT | NOT NULL | — |
| 钻头类 | TEXT | — | 分类 |
| 进给 | DOUBLE PRECISION | — | mm/min |
| 有效长度 | DOUBLE PRECISION | — | mm |

> ⚠️ 每次初始化**会 DROP 旧表**，数据从 `NCMCP/input/钻刀参数.json` 导入。

---

#### 📋 `knife` — 铣刀参数库

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| 序号 | INTEGER | — | — |
| 类别 | TEXT | NOT NULL | 刀具分类 |
| 刀具名称 | TEXT | NOT NULL | — |
| 直径 | DOUBLE PRECISION | — | mm |
| R角 | DOUBLE PRECISION | — | mm |
| 长度 | DOUBLE PRECISION | — | mm |
| 刃长 | DOUBLE PRECISION | — | mm |
| 刀号(普) | TEXT | — | 普通机床刀号 |
| 补正号(普) | TEXT | — | 普通机床补正号 |
| 转速(普) | DOUBLE PRECISION | — | rpm |
| 进给(普) | DOUBLE PRECISION | — | mm/min |
| 横越(普) | DOUBLE PRECISION | — | mm |
| 45#,A3,切深 | DOUBLE PRECISION | — | mm |
| CR12热处理前切深 | DOUBLE PRECISION | — | mm |
| CR12mov,SKD11,SKH-9,DC53,热处理前切深 | DOUBLE PRECISION | — | mm |
| P20切深 | DOUBLE PRECISION | — | mm |
| TOOLOX33 TOOLOX44切深 | DOUBLE PRECISION | — | mm |
| 合金铜切深 | DOUBLE PRECISION | — | mm |
| CR12热处理后切深 | DOUBLE PRECISION | — | mm |
| CR12mov,SKD11,SKH-9,DC53,热处理后切深 | DOUBLE PRECISION | — | mm |

> ⚠️ 每次初始化**会 DROP 旧表**，数据从 `NCMCP/input/铣刀参数.json` 导入。

---

#### 📋 归档三表（`archive_projects` → `archive_saves` → `archive_files`）

**关系**：`archive_projects` 1:N `archive_saves`，`archive_projects` 1:N `archive_files`

##### `archive_projects` — 模号表（全局唯一）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| project_name | TEXT | UNIQUE, NOT NULL | 模号名称（如 W830） |
| total_files | INTEGER | DEFAULT 0 | 累计文件数 |
| total_size | BIGINT | DEFAULT 0 | 累计大小（字节） |
| minio_prefix | TEXT | — | MinIO 前缀（如 `W830/`） |
| updated_at | TIMESTAMP | DEFAULT NOW | — |

**索引**: `idx_archive_projects_name (project_name)`

##### `archive_saves` — 保存记录表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| project_fk | INTEGER | FK → archive_projects(id), CASCADE | — |
| user_id | VARCHAR(50) | NOT NULL | 操作用户 |
| session_id | TEXT | — | 来源会话 |
| files_count | INTEGER | DEFAULT 0 | 本次保存文件数 |
| total_size | BIGINT | DEFAULT 0 | 本次保存大小 |
| saved_at | TIMESTAMP | DEFAULT NOW | — |

**索引**: `idx_archive_saves_project (project_fk)`

##### `archive_files` — 文件映射表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PK | — |
| project_fk | INTEGER | FK → archive_projects(id), CASCADE | — |
| file_type | VARCHAR(20) | NOT NULL | 类型（如 NC_Code, Report） |
| file_name | TEXT | NOT NULL | 文件名 |
| minio_key | TEXT | NOT NULL | MinIO 对象键 |
| file_size | BIGINT | DEFAULT 0 | 字节 |
| file_ext | VARCHAR(20) | — | 扩展名 |
| updated_at | TIMESTAMP | DEFAULT NOW | — |

**索引**: `idx_archive_files_project (project_fk)`, `idx_archive_files_type (file_type)`

---

## 三、常用查询示例

### 按模号查询归档文件

```sql
SELECT f.file_type, f.file_name, f.minio_key, f.file_size
FROM archive_files f
JOIN archive_projects p ON f.project_fk = p.id
WHERE p.project_name = 'W830'
ORDER BY f.file_type, f.file_name;
```

### 查询用户的所有归档记录

```sql
SELECT p.project_name, s.files_count, s.total_size, s.saved_at
FROM archive_saves s
JOIN archive_projects p ON s.project_fk = p.id
WHERE s.user_id = '5'
ORDER BY s.saved_at DESC;
```

### 查询特定材质的钻刀参数

```sql
SELECT "钻头名", "直径", "转速", "进给", "钻孔模式"
FROM drill
WHERE "材质" = 'CR12';
```

---

## 四、初始化脚本

```bash
# 建表 + 导入刀具数据（一次性）
python scripts/create_database_tables.py
```

📝 **建表脚本**: `scripts/create_database_tables.py`  
📝 **MinIO 客户端**: `utils/files/minio_client.py`  
📝 **归档业务逻辑**: `utils/core/tasks.py` (`archive_session_to_minio`)

---

**文档维护**: 如有表结构变更，请及时更新本文档。
