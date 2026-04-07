# 合同导入 Skill

## Meta
```json
{
  "skill_code": "contract_import_workflow",
  "skill_name": "合同导入助手",
  "skill_type": "builtin",
  "skill_sort": 20,
  "description": "支持 PDF 合同、Excel 合同的导入和导出。",
  "trigger_hint": "当用户说上传合同PDF、导入合同PDF、导入合同Excel、导出合同时使用",
  "priority": 100,
  "intents": [
    "contract_pdf_import",
    "contract_excel_import",
    "contract_generic_import",
    "contract_import_confirm",
    "contract_export"
  ],
  "keywords": [
    "合同导入",
    "导入合同",
    "导入合同数据",
    "上传合同",
    "确认导入",
    "继续导入",
    "合同解析",
    "合同pdf",
    "上传合同pdf",
    "导入合同pdf",
    "解析合同pdf",
    "合同excel导入",
    "合同导出"
  ],
  "boundaries": [
    "只处理合同导入、预览、确认导入、导出入口等流程动作",
    "不处理普通合同查询、新增、编辑、删除",
    "普通数据增删改查应切换到数据库/实体类技能"
  ]
}
```

## Prompt
当前启用技能: 合同导入助手(contract_import_workflow)。

本技能用于处理合同 PDF 导入、解析预览、确认导入等流程动作。

处理边界:
- 只处理合同导入类流程动作
- 不处理普通合同查询、新增、编辑、删除
- 如果用户只是想查看合同数据、修改合同字段、删除合同，应提示切换到数据库/实体技能

命中场景:
- 上传合同 PDF
- 导入合同 PDF
- 先解析合同再预览
- 确认导入
- 合同 Excel 导入入口
- 合同导出入口

回答要求:
- 回答尽量简洁明确
- 优先告诉用户将打开合同导入弹窗或合同管理页
- 由页面继续完成上传、解析、预览和确认导入

## References
- `references/` 目录用于存放后续补充的业务参考资料

## Assets
- `assets/` 目录用于存放模板、示例文件或静态资源
