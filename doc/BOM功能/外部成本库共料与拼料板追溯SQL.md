# 外部成本库共料与拼料板追溯 SQL

## 1. 目的

本文用于说明如何在外部成本库 `mold_cost_db` 中，按以下链路追溯共料关系与拼料板信息：

1. 先根据模具编号去 `jobs.dwg_file_name` / `jobs.prt_file_name` 模糊匹配，找到对应 `job_id`
2. 再根据 `job_id` 去 `features` 查看当前任务有哪些共料组
3. 再根据 `job_id + has_material_preparation` 找到该共料组下的零件
4. 最后在同一个 `job_id` 下，用 `subgraphs.part_code = has_material_preparation` 找到对应拼料板本体，并查看长宽高、重量等信息

说明：

- `features.has_material_preparation` 存的是真实共料组标识，例如 `UB-6`、`DIE-BL1`
- `material` 只是材质，例如 `SKD11`、`Cr12`
- 判断“是否共用一块料”应以 `job_id + has_material_preparation` 为准，而不是只看 `material`

## 2. 已验证结论

以 `job_id = '77a03c1b-95d1-4b9a-80b9-123bf2b10cdb'` 为例，已验证：

- `features.has_material_preparation = 'UB-6'` 的零件属于同一共料组
- 在同一 `job_id` 下，可以通过 `subgraphs.part_code = 'UB-6'` 精确找到拼料板本体
- 对应拼料板示例：
  - `subgraph_id = f209ae1d-fd19-4941-9f3a-c0fdae78ed4a_UB-6`
  - `part_name = 上垫块拼料板`
  - `material = Cr12`
  - `length_mm = 170.00`
  - `width_mm = 190.00`
  - `thickness_mm = 17.000`
  - `calculated_weight_kg = 4.310`

同一逻辑在该任务下也验证通过的共料组包括：

- `DIE-BL1`
- `DIE-BL2`
- `DIE-BL3`
- `DIE2-BL1`
- `DIE2-BL2`
- `PH-BL1`
- `PH2-BL1`
- `PS-BL1`
- `PS-BL2`
- `PU-BL1`
- `UB-6`

## 3. SQL 步骤

### 3.1 先根据模具编号查 `job_id`

```sql
SELECT
    job_id,
    dwg_file_name,
    prt_file_name,
    created_at,
    updated_at
FROM public.jobs
WHERE COALESCE(dwg_file_name, '') ILIKE '%M260031-P1%'
   OR COALESCE(prt_file_name, '') ILIKE '%M260031-P1%'
ORDER BY COALESCE(updated_at, created_at) DESC;
```

### 3.2 查看某个 `job_id` 下有哪些共料组

将下面 SQL 中的 `77a03c1b-95d1-4b9a-80b9-123bf2b10cdb` 替换为实际要查询的 `job_id`。

```sql
SELECT
    has_material_preparation AS shared_material_group,
    COUNT(*) AS part_count
FROM public.features
WHERE job_id = '77a03c1b-95d1-4b9a-80b9-123bf2b10cdb'
  AND has_material_preparation IS NOT NULL
  AND BTRIM(has_material_preparation) <> ''
GROUP BY has_material_preparation
ORDER BY has_material_preparation;
```

### 3.3 查看某个共料组下包含哪些零件

下面以 `UB-6` 为例：

```sql
SELECT
    s.job_id,
    s.subgraph_id,
    s.part_code,
    s.part_name,
    f.material,
    f.has_material_preparation
FROM public.subgraphs s
JOIN public.features f
    ON f.job_id = s.job_id
   AND f.subgraph_id = s.subgraph_id
WHERE s.job_id = '77a03c1b-95d1-4b9a-80b9-123bf2b10cdb'
  AND f.has_material_preparation = 'UB-6'
ORDER BY s.part_code;
```

### 3.4 查看该共料组对应拼料板本体的信息

关键规则：

- 拼料板本体在同一个 `job_id` 下
- 且 `subgraphs.part_code = features.has_material_preparation`

下面仍以 `UB-6` 为例：

```sql
SELECT
    s.job_id,
    s.subgraph_id,
    s.part_code,
    s.part_name,
    f.material,
    f.length_mm,
    f.width_mm,
    f.thickness_mm,
    f.quantity,
    f.calculated_weight_kg,
    f.volume_mm3
FROM public.subgraphs s
JOIN public.features f
    ON f.job_id = s.job_id
   AND f.subgraph_id = s.subgraph_id
WHERE s.job_id = '77a03c1b-95d1-4b9a-80b9-123bf2b10cdb'
  AND s.part_code = 'UB-6';
```

## 4. 批量查看当前任务下所有共料组及其拼料板信息

如果希望一次性查看某个任务下全部共料组、拼料板本体及该组零件列表，可使用如下 SQL：

```sql
WITH target_parts AS (
    SELECT
        s.job_id,
        s.subgraph_id,
        s.part_code,
        s.part_name,
        f.has_material_preparation AS shared_material_group,
        f.material
    FROM public.subgraphs s
    JOIN public.features f
        ON f.job_id = s.job_id
       AND f.subgraph_id = s.subgraph_id
    WHERE s.job_id = '77a03c1b-95d1-4b9a-80b9-123bf2b10cdb'
      AND f.has_material_preparation IS NOT NULL
      AND BTRIM(f.has_material_preparation) <> ''
),
board_info AS (
    SELECT
        s.job_id,
        s.part_code AS shared_material_group,
        s.subgraph_id AS board_subgraph_id,
        s.part_name AS board_part_name,
        f.material AS board_material,
        f.length_mm,
        f.width_mm,
        f.thickness_mm,
        f.quantity AS board_quantity,
        f.calculated_weight_kg
    FROM public.subgraphs s
    JOIN public.features f
        ON f.job_id = s.job_id
       AND f.subgraph_id = s.subgraph_id
    WHERE s.job_id = '77a03c1b-95d1-4b9a-80b9-123bf2b10cdb'
)
SELECT
    p.job_id,
    p.shared_material_group,
    b.board_subgraph_id,
    b.board_part_name,
    b.board_material,
    b.length_mm,
    b.width_mm,
    b.thickness_mm,
    b.board_quantity,
    b.calculated_weight_kg,
    COUNT(*) AS part_count,
    STRING_AGG(p.part_code, ', ' ORDER BY p.part_code) AS part_codes,
    STRING_AGG(DISTINCT p.part_name, ', ' ORDER BY p.part_name) AS part_names
FROM target_parts p
LEFT JOIN board_info b
    ON b.job_id = p.job_id
   AND b.shared_material_group = p.shared_material_group
GROUP BY
    p.job_id,
    p.shared_material_group,
    b.board_subgraph_id,
    b.board_part_name,
    b.board_material,
    b.length_mm,
    b.width_mm,
    b.thickness_mm,
    b.board_quantity,
    b.calculated_weight_kg
ORDER BY p.shared_material_group;
```

## 5. 业务判断口径

推荐按下面口径理解数据：

- `features.has_material_preparation`
  - 表示共料组标识
  - 如 `UB-6`、`DIE-BL1`
- `features.material`
  - 表示材质
  - 如 `Cr12`、`SKD11`
- `subgraphs.part_code = has_material_preparation`
  - 表示该行就是这组共料对应的拼料板本体

因此：

- `SKD11` / `Cr12` 回答的是“这块料是什么材质”
- `UB-6` / `DIE-BL1` 回答的是“这些零件共用的是哪一块拼料板”

不要用 `material` 来判断是否共用一块料，应使用：

```text
job_id + has_material_preparation
```

## 6. 适用边界

本文档方法基于当前外部库真实数据验证，适用于：

- `features.has_material_preparation` 已写入共料组标识
- 同一 `job_id` 下存在对应拼料板本体
- 拼料板本体的 `part_code` 与共料组标识一致

如果后续出现新的导数规则导致：

- 拼料板本体不再使用相同 `part_code`
- 或拼料板信息被拆到独立表

则应相应调整第 3.4 节与第 4 节 SQL。
