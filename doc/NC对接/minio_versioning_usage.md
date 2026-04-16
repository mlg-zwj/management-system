# MinIO 历史版本控制与数据库查询使用说明

本系统现已启用基于 MinIO Bucket Versioning（桶版本控制）的历史版本管理机制。此文档将说明这种架构的工作原理、数据结构以及如何进行历史版本的查询。

## 一、架构设计说明

以前的版本使用 模号/时间戳/文件 的动态目录结构来隔绝不同的归档历史，这会导致桶内目录结构随着保存次数无限膨胀。

**现在启用的新架构：**
1. **固定路径格式**：文件的 MinIO 路径（Object Key）简化为 模号/分类/文件名（例如：U2-01/NC代码/test.nc）。
2. **MinIO 原生版本控制**：桶（默认 nc-archives）已强行开启 Versioning。当多次归档向同一个固定路径上传文件时，MinIO 不会删除旧文件，而是会给每次上传分配一个全球唯一的 Version ID。
3. **数据库全量映射**：取消了以前每次保存时清理旧文件索引的粗暴做法。数据库中现在的映射关系是：
   - archive_projects：模号表。
   - archive_saves：每一次 保存/归档操作，都会产生一个全局唯一的 save_id（带有发生时间、操作人等）。
   - archive_files：文件表（Append-Only 只追加不删除）。记录了每一个具体文件的信息、所归属的 save_id、固定的 minio_key，以及最为核心的 **version_id**。

## 二、数据库结构详解

### 1. 模号表 (archive_projects)
- id (PK)
- project_name (模号)
- minio_prefix (永远为 模号/)

### 2. 保存记录表 (archive_saves)
记录每次用户触发保存的历史批次。
- id (PK)
- project_fk (关联模号ID)
- user_id, session_id, saved_at (时间)等...

### 3. 文件映射表 (archive_files)
- id (PK)
- project_fk (冗余关联模号ID)
- save_fk (核心关联！指向当次上传的 archive_saves.id)
- minio_key (文件的固定路径，如 U2-01/NC代码/test.nc)
- **version_id (核心字段！用于从 MinIO 拉取特定历史版本的文件)**
- file_type, file_name ...

## 三、如何查询历史数据？

### 场景一：在 MinIO 管理页面（Web UI）操作
1. 登录 MinIO 控制台，进入 nc-archives Bucket。
2. 找到您关心的模号目录，浏览到具体的文件（如 test.nc）。
3. 开启右上角的 **Show Versions** 按钮（或时钟图标），即可看到该文件的所有历史版本。
4. 可以直接在此处下载某个历史版本，或者将其设为当前版本。

### 场景二：在前端/业务系统中展示历史批次列表
**需求**：展示一个模号之前所有保存过的版本（类似于 Git Commits 列表）。
**SQL 查询**：
`sql
SELECT id, saved_at, files_count, total_size, user_id 
FROM archive_saves 
WHERE project_fk = (SELECT id FROM archive_projects WHERE project_name = 'U2-01')
ORDER BY saved_at DESC;
``n这样您就能拿到一个时间轴列表。

### 场景三：获取某个历史批次的具体文件列表
**需求**：用户点击了10月2日的某一次历史保存（假设对应的 archive_saves.id = 5），想要下载那次的文件。
**SQL 查询**：
`sql
SELECT file_type, file_name, minio_key, version_id 
FROM archive_files 
WHERE save_fk = 5;
``n
### 场景四：后端下载或生成历史文件的下载链接
拿到上一环节查出来的 minio_key 和 version_id 后，通过 Python 的 MinIO 客户端执行操作：

`python
from utils.files.minio_client import MinIOClient

minio = MinIOClient.get_instance()

object_key = \U2-01/NC代码/test.nc\
version_id = \e2a223f1-02dc-4680-a359-bb43e06ab64a\

# 1. 生成带签名的临时下载链接给前端（指定了 version_id，必然只会下到那个历史版本）
download_url = minio.get_presigned_url(
    object_name=object_key, 
    version_id=version_id, 
    expires_hours=1
)

# 2. 如果后端想要将其直接拉回本地做处理
minio.download_file(
    object_name=object_key, 
    file_path=\/tmp/historical_test.nc\, 
    version_id=version_id
)
``n
## 四、升级/回滚注意事项

1. 此更新需要刷新数据库表结构，您可以执行更新数据库的脚本来确保表拥有新增的 save_fk 和 version_id 字段。
2. scripts/create_database_tables.py 已经适配了最新的表结构。您可以根据需求增量 ALTER TABLE 或完全重新初始化表结构。
