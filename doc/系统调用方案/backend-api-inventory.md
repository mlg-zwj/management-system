# Backend API Inventory

- Project: `ruoyi-fastapi-backend`
- Base path: `/dev-api`
- Scope: static scan of controller routes under `module_admin`, `module_ai`, `module_generator`
- Notes: includes controller file, prefix, tags, auth summary, and route-to-handler mapping

## module_admin

### `assembly_controller`

- File: `module_admin/controller/assembly_controller.py`
- Prefix: `/system/assembly`
- Tags: `数据管理-组装管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/assembly/list` | `get_system_assembly_list` |
| `POST` | `/system/assembly` | `add_system_assembly` |
| `PUT` | `/system/assembly` | `edit_system_assembly` |
| `DELETE` | `/system/assembly/{assembly_ids}` | `delete_system_assembly` |
| `GET` | `/system/assembly/{assembly_id}` | `query_detail_system_assembly` |
| `PUT` | `/system/assembly/{assembly_id}/start` | `start_system_assembly` |
| `PUT` | `/system/assembly/{assembly_id}/complete` | `complete_system_assembly` |
| `PUT` | `/system/assembly/{assembly_id}/cancel` | `cancel_system_assembly` |

### `auxiliary_resource_controller`

- File: `module_admin/controller/auxiliary_resource_controller.py`
- Prefix: `/system/auxiliary-resource`
- Tags: `设备管理-辅资源管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/auxiliary-resource/list` | `get_system_auxiliary_resource_list` |
| `POST` | `/system/auxiliary-resource` | `add_system_auxiliary_resource` |
| `PUT` | `/system/auxiliary-resource` | `edit_system_auxiliary_resource` |
| `DELETE` | `/system/auxiliary-resource/{auxiliary_resource_ids}` | `delete_system_auxiliary_resource` |
| `GET` | `/system/auxiliary-resource/{auxiliary_resource_id}` | `query_detail_system_auxiliary_resource` |

### `bom_controller`

- File: `module_admin/controller/bom_controller.py`
- Prefix: `/system/bom`
- Tags: `系统管理-BOM管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/bom/list` | `get_system_bom_list` |
| `GET` | `/system/bom/report/mold-summary` | `get_bom_mold_summary_report` |
| `GET` | `/system/bom/report/material-summary` | `get_bom_material_summary_report` |
| `GET` | `/system/bom/report/purchase-progress` | `get_bom_purchase_progress_report` |
| `GET` | `/system/bom/report/pending-purchase` | `get_bom_pending_purchase_report` |
| `POST` | `/system/bom` | `add_system_bom` |
| `PUT` | `/system/bom` | `edit_system_bom` |
| `DELETE` | `/system/bom/{bom_ids}` | `delete_system_bom` |
| `GET` | `/system/bom/shortage/{mold_id}` | `get_bom_shortage_by_mold` |
| `GET` | `/system/bom/{bom_id}` | `query_detail_system_bom` |

### `cache_controller`

- File: `module_admin/controller/cache_controller.py`
- Prefix: `/monitor/cache`
- Tags: `系统监控-缓存监控`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/monitor/cache` | `get_monitor_cache_info` |
| `GET` | `/monitor/cache/getNames` | `get_monitor_cache_name` |
| `GET` | `/monitor/cache/getKeys/{cache_name}` | `get_monitor_cache_key` |
| `GET` | `/monitor/cache/getValue/{cache_name}/{cache_key}` | `get_monitor_cache_value` |
| `DELETE` | `/monitor/cache/clearCacheName/{cache_name}` | `clear_monitor_cache_name` |
| `DELETE` | `/monitor/cache/clearCacheKey/{cache_key}` | `clear_monitor_cache_key` |
| `DELETE` | `/monitor/cache/clearCacheAll` | `clear_monitor_cache_all` |

### `captcha_controller`

- File: `module_admin/controller/captcha_controller.py`
- Prefix: `/`
- Tags: `验证码模块`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/captchaImage` | `get_captcha_image` |

### `common_controller`

- File: `module_admin/controller/common_controller.py`
- Prefix: `/common`
- Tags: `通用模块`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `POST` | `/common/upload` | `common_upload` |
| `GET` | `/common/download` | `common_download` |
| `GET` | `/common/download/resource` | `common_download_resource` |

### `config_controller`

- File: `module_admin/controller/config_controller.py`
- Prefix: `/system/config`
- Tags: `系统管理-参数管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/config/list` | `get_system_config_list` |
| `POST` | `/system/config` | `add_system_config` |
| `PUT` | `/system/config` | `edit_system_config` |
| `DELETE` | `/system/config/refreshCache` | `refresh_system_config` |
| `DELETE` | `/system/config/{config_ids}` | `delete_system_config` |
| `GET` | `/system/config/{config_id}` | `query_detail_system_config` |
| `GET` | `/system/config/configKey/{config_key}` | `query_system_config` |
| `POST` | `/system/config/export` | `export_system_config_list` |

### `contract_controller`

- File: `module_admin/controller/contract_controller.py`
- Prefix: `/system/contract`
- Tags: `系统管理-合同管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/contract/list` | `get_system_contract_list` |
| `POST` | `/system/contract/export` | `export_system_contract_list` |
| `POST` | `/system/contract` | `add_system_contract` |
| `PUT` | `/system/contract` | `edit_system_contract` |
| `DELETE` | `/system/contract/{contract_id}` | `delete_system_contract` |
| `GET` | `/system/contract/{contract_id}` | `query_detail_system_contract` |
| `GET` | `/system/contract/detail/no/{contract_no}` | `query_detail_system_contract_by_no` |
| `GET` | `/system/contract/attachment/preview` | `preview_contract_attachment` |
| `GET` | `/system/contract/change/list/{contract_id}` | `get_system_contract_change_list` |
| `GET` | `/system/contract/change/{change_id}` | `get_system_contract_change` |
| `POST` | `/system/contract/change` | `add_system_contract_change` |
| `PUT` | `/system/contract/change` | `edit_system_contract_change` |
| `DELETE` | `/system/contract/change/{change_id}` | `delete_system_contract_change` |
| `GET` | `/system/contract/paymentPlan/list/{contract_id}` | `get_system_payment_plan_list` |
| `POST` | `/system/contract/paymentPlan` | `add_system_payment_plan` |
| `PUT` | `/system/contract/paymentPlan` | `edit_system_payment_plan` |
| `DELETE` | `/system/contract/paymentPlan/{plan_id}` | `delete_system_payment_plan` |
| `GET` | `/system/contract/paymentRecord/list/{contract_id}` | `get_system_payment_record_list` |
| `POST` | `/system/contract/paymentRecord` | `add_system_payment_record` |
| `PUT` | `/system/contract/paymentRecord` | `edit_system_payment_record` |
| `DELETE` | `/system/contract/paymentRecord/{record_id}` | `delete_system_payment_record` |

### `delivery_change_controller`

- File: `module_admin/controller/delivery_change_controller.py`
- Prefix: `/system/deliveryChange`
- Tags: `业务管理-变更管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/deliveryChange/list` | `list_delivery_change` |
| `GET` | `/system/deliveryChange/{id}` | `get_delivery_change` |
| `POST` | `/system/deliveryChange` | `add_delivery_change` |
| `PUT` | `/system/deliveryChange` | `update_delivery_change` |
| `DELETE` | `/system/deliveryChange/{ids}` | `delete_delivery_change` |
| `PUT` | `/system/deliveryChange/approve` | `approve_delivery_change` |

### `dept_controller`

- File: `module_admin/controller/dept_controller.py`
- Prefix: `/system/dept`
- Tags: `系统管理-部门管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/dept/list/exclude/{dept_id}` | `get_system_dept_tree_for_edit_option` |
| `GET` | `/system/dept/list` | `get_system_dept_list` |
| `POST` | `/system/dept` | `add_system_dept` |
| `PUT` | `/system/dept` | `edit_system_dept` |
| `DELETE` | `/system/dept/{dept_ids}` | `delete_system_dept` |
| `GET` | `/system/dept/{dept_id}` | `query_detail_system_dept` |

### `design_change_controller`

- File: `module_admin/controller/design_change_controller.py`
- Prefix: `/designChange/apply`
- Tags: `设变管理-设变申请`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/designChange/apply/list` | `get_design_change_list` |
| `POST` | `/designChange/apply` | `add_design_change` |
| `PUT` | `/designChange/apply` | `edit_design_change` |
| `DELETE` | `/designChange/apply/{design_change_ids}` | `delete_design_change` |
| `GET` | `/designChange/apply/{design_change_id}` | `query_detail_design_change` |
| `POST` | `/designChange/apply/submit/{design_change_id}` | `submit_design_change` |
| `POST` | `/designChange/apply/review` | `review_design_change` |
| `POST` | `/designChange/apply/confirm` | `confirm_design_change` |
| `GET` | `/designChange/apply/analyze` | `analyze_design_change_impact` |
| `GET` | `/designChange/apply/item/list/{change_id}` | `get_design_change_item_list` |
| `POST` | `/designChange/apply/item` | `add_design_change_item` |
| `POST` | `/designChange/apply/item/batch` | `batch_add_design_change_item` |
| `PUT` | `/designChange/apply/item` | `edit_design_change_item` |
| `DELETE` | `/designChange/apply/item/{item_ids}` | `delete_design_change_item` |
| `POST` | `/designChange/apply/item/execute` | `execute_design_change_item` |

### `dict_controller`

- File: `module_admin/controller/dict_controller.py`
- Prefix: `/system/dict`
- Tags: `系统管理-字典管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/dict/type/list` | `get_system_dict_type_list` |
| `POST` | `/system/dict/type` | `add_system_dict_type` |
| `PUT` | `/system/dict/type` | `edit_system_dict_type` |
| `DELETE` | `/system/dict/type/refreshCache` | `refresh_system_dict` |
| `DELETE` | `/system/dict/type/{dict_ids}` | `delete_system_dict_type` |
| `GET` | `/system/dict/type/optionselect` | `query_system_dict_type_options` |
| `GET` | `/system/dict/type/{dict_id}` | `query_detail_system_dict_type` |
| `POST` | `/system/dict/type/export` | `export_system_dict_type_list` |
| `GET` | `/system/dict/data/type/{dict_type}` | `query_system_dict_type_data` |
| `GET` | `/system/dict/data/list` | `get_system_dict_data_list` |
| `POST` | `/system/dict/data` | `add_system_dict_data` |
| `PUT` | `/system/dict/data` | `edit_system_dict_data` |
| `DELETE` | `/system/dict/data/{dict_codes}` | `delete_system_dict_data` |
| `GET` | `/system/dict/data/{dict_code}` | `query_detail_system_dict_data` |
| `POST` | `/system/dict/data/export` | `export_system_dict_data_list` |

### `equipment_controller`

- File: `module_admin/controller/equipment_controller.py`
- Prefix: `/system/equipment`
- Tags: `设备管理-主资源管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/equipment/list` | `list_equipment` |
| `GET` | `/system/equipment/{equipment_id}` | `get_equipment` |
| `POST` | `/system/equipment` | `add_equipment` |
| `PUT` | `/system/equipment` | `update_equipment` |
| `DELETE` | `/system/equipment/{equipment_ids}` | `delete_equipment` |
| `POST` | `/system/equipment/export` | `export_equipment_list` |

### `equipment_operation_controller`

- File: `module_admin/controller/equipment_operation_controller.py`
- Prefix: `/system/equipmentOperation`
- Tags: `系统管理-设备工序关联`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/equipmentOperation/list` | `get_equipment_operation_list` |
| `GET` | `/system/equipmentOperation/{equipment_operation_id}` | `get_equipment_operation_detail` |
| `POST` | `/system/equipmentOperation` | `add_equipment_operation` |
| `POST` | `/system/equipmentOperation/batch` | `batch_add_equipment_operation` |
| `PUT` | `/system/equipmentOperation` | `edit_equipment_operation` |
| `DELETE` | `/system/equipmentOperation/{equipment_operation_ids}` | `delete_equipment_operation` |
| `GET` | `/system/equipmentOperation/byEquipment/{equipment_id}` | `get_operations_by_equipment` |
| `GET` | `/system/equipmentOperation/byOperation/{operation_id}` | `get_equipment_by_operation` |

### `equipment_time_window_controller`

- File: `module_admin/controller/equipment_time_window_controller.py`
- Prefix: `/system/equipmentTimeWindow`
- Tags: `系统管理-设备可用时间窗`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/equipmentTimeWindow/list` | `get_equipment_time_window_list` |
| `GET` | `/system/equipmentTimeWindow/{equipment_time_window_id}` | `get_equipment_time_window_detail` |
| `POST` | `/system/equipmentTimeWindow` | `add_equipment_time_window` |
| `POST` | `/system/equipmentTimeWindow/batch` | `batch_add_equipment_time_window` |
| `PUT` | `/system/equipmentTimeWindow` | `edit_equipment_time_window` |
| `DELETE` | `/system/equipmentTimeWindow/{equipment_time_window_ids}` | `delete_equipment_time_window` |
| `GET` | `/system/equipmentTimeWindow/byEquipment/{equipment_id}` | `get_time_windows_by_equipment` |

### `equipment_type_controller`

- File: `module_admin/controller/equipment_type_controller.py`
- Prefix: `/system/equipment_type`
- Tags: `设备类型管理`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/equipment_type/list` | `list_equipment_type` |
| `GET` | `/system/equipment_type/{id}` | `get_equipment_type` |
| `POST` | `/system/equipment_type` | `add_equipment_type` |
| `PUT` | `/system/equipment_type` | `update_equipment_type` |
| `DELETE` | `/system/equipment_type/{ids}` | `delete_equipment_type` |

### `equipment_unavailable_controller`

- File: `module_admin/controller/equipment_unavailable_controller.py`
- Prefix: `/system/equipmentUnavailable`
- Tags: `系统管理-设备不可用区间`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/equipmentUnavailable/list` | `get_equipment_unavailable_list` |
| `GET` | `/system/equipmentUnavailable/{equipment_unavailable_id}` | `get_equipment_unavailable_detail` |
| `POST` | `/system/equipmentUnavailable` | `add_equipment_unavailable` |
| `PUT` | `/system/equipmentUnavailable` | `edit_equipment_unavailable` |
| `DELETE` | `/system/equipmentUnavailable/{equipment_unavailable_ids}` | `delete_equipment_unavailable` |
| `GET` | `/system/equipmentUnavailable/byEquipment/{equipment_id}` | `get_unavailable_by_equipment` |

### `inbound_allocation_controller`

- File: `module_admin/controller/inbound_allocation_controller.py`
- Prefix: `/inbound/allocation`
- Tags: `仓库管理-入库分配`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/inbound/allocation/list` | `get_allocation_list` |
| `GET` | `/inbound/allocation/{allocation_id}` | `query_allocation_detail` |
| `GET` | `/inbound/allocation/requirements/{material_id}` | `get_material_requirements` |
| `POST` | `/inbound/allocation/allocate` | `allocate_to_mold` |
| `DELETE` | `/inbound/allocation/{allocation_ids}` | `delete_allocation` |

### `job_controller`

- File: `module_admin/controller/job_controller.py`
- Prefix: `/monitor`
- Tags: `系统监控-定时任务`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/monitor/job/list` | `get_system_job_list` |
| `POST` | `/monitor/job` | `add_system_job` |
| `PUT` | `/monitor/job` | `edit_system_job` |
| `PUT` | `/monitor/job/changeStatus` | `change_system_job_status` |
| `PUT` | `/monitor/job/run` | `execute_system_job` |
| `DELETE` | `/monitor/job/{job_ids}` | `delete_system_job` |
| `GET` | `/monitor/job/{job_id}` | `query_detail_system_job` |
| `POST` | `/monitor/job/export` | `export_system_job_list` |
| `GET` | `/monitor/jobLog/list` | `get_system_job_log_list` |
| `DELETE` | `/monitor/jobLog/clean` | `clear_system_job_log` |
| `DELETE` | `/monitor/jobLog/{job_log_ids}` | `delete_system_job_log` |
| `POST` | `/monitor/jobLog/export` | `export_system_job_log_list` |

### `log_controller`

- File: `module_admin/controller/log_controller.py`
- Prefix: `/monitor`
- Tags: `系统管理-日志管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/monitor/operlog/list` | `get_system_operation_log_list` |
| `DELETE` | `/monitor/operlog/clean` | `clear_system_operation_log` |
| `DELETE` | `/monitor/operlog/{oper_ids}` | `delete_system_operation_log` |
| `POST` | `/monitor/operlog/export` | `export_system_operation_log_list` |
| `GET` | `/monitor/logininfor/list` | `get_system_login_log_list` |
| `DELETE` | `/monitor/logininfor/clean` | `clear_system_login_log` |
| `DELETE` | `/monitor/logininfor/{info_ids}` | `delete_system_login_log` |
| `GET` | `/monitor/logininfor/unlock/{user_name}` | `unlock_system_user` |
| `POST` | `/monitor/logininfor/export` | `export_system_login_log_list` |

### `login_controller`

- File: `module_admin/controller/login_controller.py`
- Prefix: `/`
- Tags: `登录模块`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `POST` | `/login` | `login` |
| `GET` | `/getInfo` | `get_login_user_info` |
| `GET` | `/getRouters` | `get_login_user_routers` |
| `POST` | `/register` | `register_user` |
| `POST` | `/logout` | `logout` |

### `material_batch_controller`

- File: `module_admin/controller/material_batch_controller.py`
- Prefix: `/material/batch`
- Tags: `Warehouse Management - Material Batch`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/material/batch/list` | `get_material_batch_list` |
| `GET` | `/material/batch/{material_batch_id}` | `query_detail_material_batch` |
| `DELETE` | `/material/batch/{material_batch_ids}` | `delete_material_batch` |

### `material_check_controller`

- File: `module_admin/controller/material_check_controller.py`
- Prefix: `/material/check`
- Tags: `仓储管理-物料齐套检查`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/material/check/record/list` | `get_record_list` |
| `GET` | `/material/check/detail/list` | `get_detail_list` |
| `GET` | `/material/check/record/{record_id}` | `query_record_detail` |
| `POST` | `/material/check/execute/{mold_id}` | `execute_check` |
| `DELETE` | `/material/check/{record_ids}` | `delete_record` |

### `material_controller`

- File: `module_admin/controller/material_controller.py`
- Prefix: `/system/material`
- Tags: `主数据-物料管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/material/list` | `list_material` |
| `GET` | `/system/material/{id}` | `get_material` |
| `POST` | `/system/material` | `add_material` |
| `PUT` | `/system/material` | `update_material` |
| `DELETE` | `/system/material/{ids}` | `delete_material` |

### `material_inbound_controller`

- File: `module_admin/controller/material_inbound_controller.py`
- Prefix: `/material/inbound`
- Tags: `Warehouse Management - Material Inbound`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/material/inbound/list` | `get_material_inbound_list` |
| `POST` | `/material/inbound` | `add_material_inbound` |
| `PUT` | `/material/inbound` | `edit_material_inbound` |
| `DELETE` | `/material/inbound/{material_inbound_ids}` | `delete_material_inbound` |
| `GET` | `/material/inbound/{material_inbound_id}` | `query_detail_material_inbound` |
| `PUT` | `/material/inbound/{material_inbound_id}/confirm` | `confirm_material_inbound` |

### `material_inbound_detail_controller`

- File: `module_admin/controller/material_inbound_detail_controller.py`
- Prefix: `/material/inbound/detail`
- Tags: `仓储管理-物料入库明细`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/material/inbound/detail/list` | `get_material_inbound_detail_list` |
| `GET` | `/material/inbound/detail/byInboundId/{inbound_id}` | `get_material_inbound_detail_list_by_inbound_id` |
| `POST` | `/material/inbound/detail` | `add_material_inbound_detail` |
| `PUT` | `/material/inbound/detail` | `edit_material_inbound_detail` |
| `DELETE` | `/material/inbound/detail/{material_inbound_detail_ids}` | `delete_material_inbound_detail` |
| `GET` | `/material/inbound/detail/{material_inbound_detail_id}` | `query_detail_material_inbound_detail` |

### `material_inbound_push_controller`

- File: `module_admin/controller/material_inbound_push_controller.py`
- Prefix: `/material/inbound`
- Tags: `Warehouse Management - Material Inbound Push`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `WEBSOCKET` | `/material/inbound/ws` | `material_inbound_ws` |

### `material_mobile_controller`

- File: `module_admin/controller/material_mobile_controller.py`
- Prefix: `/material/mobile`
- Tags: `warehouse-mobile-material-io`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/material/mobile/materials` | `get_mobile_material_options` |
| `GET` | `/material/mobile/warehouses` | `get_mobile_warehouse_options` |
| `GET` | `/material/mobile/partners` | `get_mobile_partner_options` |
| `GET` | `/material/mobile/batches` | `get_mobile_batch_options` |
| `GET` | `/material/mobile/inbound/list` | `get_mobile_inbound_list` |
| `POST` | `/material/mobile/inbound/save` | `save_mobile_inbound` |
| `GET` | `/material/mobile/outbound/list` | `get_mobile_outbound_list` |
| `POST` | `/material/mobile/outbound/save` | `save_mobile_outbound` |

### `menu_controller`

- File: `module_admin/controller/menu_controller.py`
- Prefix: `/system/menu`
- Tags: `系统管理-菜单管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/menu/treeselect` | `get_system_menu_tree` |
| `GET` | `/system/menu/roleMenuTreeselect/{role_id}` | `get_system_role_menu_tree` |
| `GET` | `/system/menu/list` | `get_system_menu_list` |
| `POST` | `/system/menu` | `add_system_menu` |
| `PUT` | `/system/menu` | `edit_system_menu` |
| `DELETE` | `/system/menu/{menu_ids}` | `delete_system_menu` |
| `GET` | `/system/menu/{menu_id}` | `query_detail_system_menu` |

### `message_center_controller`

- File: `module_admin/controller/message_center_controller.py`
- Prefix: `/system/message`
- Tags: `工作台-消息中心`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/message/list` | `get_message_center_list` |
| `GET` | `/system/message/detail` | `get_message_center_detail` |
| `PUT` | `/system/message/read` | `mark_message_center_read` |
| `PUT` | `/system/message/readAll` | `mark_all_message_center_read` |

### `mold_controller`

- File: `module_admin/controller/mold_controller.py`
- Prefix: `/system/mold`
- Tags: `系统管理-模具管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/mold/list` | `get_system_mold_list` |
| `POST` | `/system/mold` | `add_system_mold` |
| `PUT` | `/system/mold` | `edit_system_mold` |
| `DELETE` | `/system/mold/{mold_ids}` | `delete_system_mold` |
| `GET` | `/system/mold/{mold_id}` | `query_detail_system_mold` |
| `GET` | `/system/mold/amount/{mold_id}` | `get_mold_amount` |
| `GET` | `/system/mold/amount/list/mold/{mold_id}` | `get_mold_amount_list_by_mold_id` |
| `GET` | `/system/mold/amount/list/{project_id}` | `get_mold_amount_list` |
| `POST` | `/system/mold/amount` | `add_mold_amount` |
| `PUT` | `/system/mold/amount` | `edit_mold_amount` |
| `DELETE` | `/system/mold/amount/{amount_id}` | `delete_mold_amount` |

### `notice_controller`

- File: `module_admin/controller/notice_controller.py`
- Prefix: `/system/notice`
- Tags: `系统管理-通知公告管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/notice/list` | `get_system_notice_list` |
| `POST` | `/system/notice` | `add_system_notice` |
| `PUT` | `/system/notice` | `edit_system_notice` |
| `DELETE` | `/system/notice/{notice_ids}` | `delete_system_notice` |
| `GET` | `/system/notice/{notice_id}` | `query_detail_system_post` |

### `online_controller`

- File: `module_admin/controller/online_controller.py`
- Prefix: `/monitor/online`
- Tags: `系统监控-在线用户`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/monitor/online/list` | `get_monitor_online_list` |
| `DELETE` | `/monitor/online/{token_ids}` | `delete_monitor_online` |

### `operation_controller`

- File: `module_admin/controller/operation_controller.py`
- Prefix: `/system/operation`
- Tags: `工序管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/operation/list` | `list_operation` |
| `GET` | `/system/operation/{operation_id}` | `get_operation` |
| `POST` | `/system/operation` | `add_operation` |
| `PUT` | `/system/operation` | `update_operation` |
| `DELETE` | `/system/operation/{operation_ids}` | `delete_operation` |

### `outsource_order_controller`

- File: `module_admin/controller/outsource_order_controller.py`
- Prefix: `/system/outsourceOrder`
- Tags: `系统管理-委外管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/outsourceOrder/list` | `get_system_outsource_order_list` |
| `GET` | `/system/outsourceOrder/{outsource_order_id}` | `query_detail_system_outsource_order` |
| `POST` | `/system/outsourceOrder` | `add_system_outsource_order` |
| `PUT` | `/system/outsourceOrder` | `edit_system_outsource_order` |
| `DELETE` | `/system/outsourceOrder/{outsource_order_ids}` | `delete_system_outsource_order` |
| `POST` | `/system/outsourceOrder/send/{outsource_order_id}` | `send_outsource_order` |
| `POST` | `/system/outsourceOrder/complete/{outsource_order_id}` | `complete_outsource_order` |
| `POST` | `/system/outsourceOrder/cancel/{outsource_order_id}` | `cancel_outsource_order` |
| `GET` | `/system/outsourceOrder/tracking/{outsource_order_id}` | `get_outsource_tracking_list` |
| `POST` | `/system/outsourceOrder/tracking` | `add_outsource_tracking` |

### `part_check_controller`

- File: `module_admin/controller/part_check_controller.py`
- Prefix: `/part/check`
- Tags: `生产管理-零件齐套检查`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/part/check/record/list` | `get_record_list` |
| `GET` | `/part/check/detail/list` | `get_detail_list` |
| `GET` | `/part/check/record/{record_id}` | `query_record_detail` |
| `POST` | `/part/check/execute/{mold_id}` | `execute_check` |
| `DELETE` | `/part/check/{record_ids}` | `delete_record` |

### `part_controller`

- File: `module_admin/controller/part_controller.py`
- Prefix: `/system/part`
- Tags: `系统管理-零件管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/part/list` | `get_system_part_list` |
| `POST` | `/system/part` | `add_system_part` |
| `PUT` | `/system/part` | `edit_system_part` |
| `DELETE` | `/system/part/{part_ids}` | `delete_system_part` |
| `GET` | `/system/part/{part_id}` | `query_detail_system_part` |
| `GET` | `/system/part/{part_id}/operations` | `query_part_process_operations` |
| `POST` | `/system/part/import` | `import_system_part_excel` |
| `POST` | `/system/part/import-json` | `import_system_part_json` |

### `partner_controller`

- File: `module_admin/controller/partner_controller.py`
- Prefix: `/system/partner`
- Tags: `system-partner`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/partner/list` | `get_system_partner_list` |
| `POST` | `/system/partner` | `add_system_partner` |
| `PUT` | `/system/partner` | `edit_system_partner` |
| `DELETE` | `/system/partner/{partner_ids}` | `delete_system_partner` |
| `GET` | `/system/partner/{partner_id}` | `query_detail_system_partner` |

### `pdf_import_controller`

- File: `module_admin/controller/pdf_import_controller.py`
- Prefix: `/system/contract/pdf`
- Tags: `系统管理-PDF导入`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `POST` | `/system/contract/pdf/upload` | `upload_pdf` |
| `GET` | `/system/contract/pdf/files` | `list_pdf_files` |
| `POST` | `/system/contract/pdf/extract` | `extract_pdf` |
| `POST` | `/system/contract/pdf/analyze` | `analyze_pdf` |
| `POST` | `/system/contract/pdf/process` | `process_pdf` |
| `GET` | `/system/contract/pdf/source/{filename}` | `download_pdf_source` |
| `GET` | `/system/contract/pdf/excel/{filename}` | `download_excel` |
| `GET` | `/system/contract/pdf/excel/preview/{filename}` | `preview_excel` |
| `POST` | `/system/contract/pdf/excel/upload` | `upload_excel` |
| `POST` | `/system/contract/pdf/excel/prepare-chat-attachment` | `prepare_chat_excel_attachment` |
| `POST` | `/system/contract/pdf/excel/import` | `import_excel_data` |
| `GET` | `/system/contract/pdf/excel/list` | `list_excel_files` |

### `post_controller`

- File: `module_admin/controller/post_controller.py`
- Prefix: `/system/post`
- Tags: `系统管理-岗位管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/post/list` | `get_system_post_list` |
| `POST` | `/system/post` | `add_system_post` |
| `PUT` | `/system/post` | `edit_system_post` |
| `DELETE` | `/system/post/{post_ids}` | `delete_system_post` |
| `GET` | `/system/post/{post_id}` | `query_detail_system_post` |
| `POST` | `/system/post/export` | `export_system_post_list` |

### `procedure_work_report_controller`

- File: `module_admin/controller/procedure_work_report_controller.py`
- Prefix: `/production/procedureWorkReport`
- Tags: `生产管理-工序报工`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/production/procedureWorkReport/list` | `get_procedure_work_report_list` |
| `GET` | `/production/procedureWorkReport/orders` | `get_procedure_work_report_orders` |
| `GET` | `/production/procedureWorkReport/{report_id}` | `get_procedure_work_report_detail` |
| `POST` | `/production/procedureWorkReport` | `add_procedure_work_report` |
| `DELETE` | `/production/procedureWorkReport/{report_ids}` | `delete_procedure_work_report` |

### `procedure_work_report_mobile_controller`

- File: `module_admin/controller/procedure_work_report_mobile_controller.py`
- Prefix: `/production/workReport/mobile`
- Tags: `production-procedure-work-report-mobile`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/production/workReport/mobile/list` | `get_mobile_procedure_work_report_list` |
| `GET` | `/production/workReport/mobile/orders` | `get_mobile_procedure_work_report_orders` |
| `POST` | `/production/workReport/mobile/save` | `save_mobile_procedure_work_report` |

### `process_controller`

- File: `module_admin/controller/process_controller.py`
- Prefix: `/system/process`
- Tags: `工艺管理`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/process/list` | `list_process` |
| `GET` | `/system/process/{process_id}` | `get_process` |
| `GET` | `/system/process/numbers/all` | `get_all_process_numbers` |
| `POST` | `/system/process` | `add_process` |
| `PUT` | `/system/process` | `update_process` |
| `DELETE` | `/system/process/{process_ids}` | `delete_process` |
| `GET` | `/system/process/{process_id}/operations` | `get_process_operations` |
| `PUT` | `/system/process/{process_id}/operations` | `update_process_operations` |

### `production_dashboard_controller`

- File: `module_admin/controller/production_dashboard_controller.py`
- Prefix: `/production/dashboard`
- Tags: `生产管理-生产驾驶舱`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/production/dashboard/overview` | `get_production_dashboard_overview` |
| `GET` | `/production/dashboard/bom-overview` | `get_production_dashboard_bom_overview` |

### `production_exception_controller`

- File: `module_admin/controller/production_exception_controller.py`
- Prefix: `/production/exception`
- Tags: `生产管理-异常管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/production/exception/list` | `get_production_exception_list` |
| `GET` | `/production/exception/{exception_id}` | `get_production_exception_detail` |
| `POST` | `/production/exception` | `add_production_exception` |
| `POST` | `/production/exception/update` | `update_production_exception` |

### `production_schedule_controller`

- File: `module_admin/controller/production_schedule_controller.py`
- Prefix: `/system/productionSchedule`
- Tags: `排产管理`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/productionSchedule/list` | `list_production_schedule` |
| `GET` | `/system/productionSchedule/{id}` | `get_production_schedule` |
| `POST` | `/system/productionSchedule` | `add_production_schedule` |
| `PUT` | `/system/productionSchedule` | `update_production_schedule` |
| `DELETE` | `/system/productionSchedule/{ids}` | `delete_production_schedule` |
| `PUT` | `/system/productionSchedule/{id}/confirm` | `confirm_production_schedule` |
| `PUT` | `/system/productionSchedule/{id}/cancel` | `cancel_production_schedule` |
| `GET` | `/system/productionSchedule/molds/available` | `get_available_molds` |
| `GET` | `/system/productionSchedule/{schedule_id}/details` | `get_schedule_details` |
| `POST` | `/system/productionSchedule/details` | `add_schedule_detail` |
| `POST` | `/system/productionSchedule/details/batch` | `batch_add_schedule_details` |
| `PUT` | `/system/productionSchedule/details` | `update_schedule_detail` |
| `DELETE` | `/system/productionSchedule/details/{ids}` | `delete_schedule_detail` |
| `PUT` | `/system/productionSchedule/details/{detail_id}/start` | `start_production` |
| `PUT` | `/system/productionSchedule/details/{detail_id}/complete` | `complete_production` |
| `POST` | `/system/productionSchedule/algorithm/auto` | `auto_schedule` |
| `POST` | `/system/productionSchedule/algorithm/backward` | `backward_schedule` |
| `POST` | `/system/productionSchedule/algorithm/gantt` | `generate_gantt` |

### `project_controller`

- File: `module_admin/controller/project_controller.py`
- Prefix: `/system/project`
- Tags: `系统管理-项目管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/project/list` | `get_system_project_list` |
| `POST` | `/system/project/export` | `export_system_project_list` |
| `POST` | `/system/project/import` | `import_system_project_excel` |
| `POST` | `/system/project` | `add_system_project` |
| `PUT` | `/system/project` | `edit_system_project` |
| `DELETE` | `/system/project/{project_ids}` | `delete_system_project` |
| `GET` | `/system/project/{project_id}` | `query_detail_system_project` |
| `GET` | `/system/project/{project_id}/outsourcePackage` | `query_project_outsource_package` |
| `PUT` | `/system/project/{project_id}/outsourcePackage` | `edit_project_outsource_package` |
| `GET` | `/system/project/{project_id}/outsourcePackage/trace` | `query_project_outsource_package_trace` |
| `GET` | `/system/project/{project_id}/designChanges` | `query_project_design_changes` |
| `POST` | `/system/project/{project_id}/designChanges` | `add_project_design_change` |
| `POST` | `/system/project/designChanges/{design_change_id}/submit` | `submit_project_design_change` |
| `POST` | `/system/project/designChanges/review` | `review_project_design_change` |
| `POST` | `/system/project/designChanges/confirm` | `confirm_project_design_change` |
| `GET` | `/system/project/{project_id}/delayAgreements` | `query_project_delay_agreements` |
| `POST` | `/system/project/{project_id}/delayAgreements` | `add_project_delay_agreement` |
| `PUT` | `/system/project/{project_id}/delayAgreements` | `edit_project_delay_agreement` |
| `GET` | `/system/project/{project_id}/qualityAgreements` | `query_project_quality_agreements` |
| `POST` | `/system/project/{project_id}/qualityAgreements` | `add_project_quality_agreement` |
| `PUT` | `/system/project/{project_id}/qualityAgreements` | `edit_project_quality_agreement` |

### `project_node_controller`

- File: `module_admin/controller/project_node_controller.py`
- Prefix: `/system/projectNode`
- Tags: `系统管理-项目流程节点`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/projectNode/list` | `get_system_project_node_list` |
| `GET` | `/system/projectNode/project/{project_id}` | `get_project_nodes_by_project_id` |
| `GET` | `/system/projectNode/progress/{project_id}` | `get_project_progress` |
| `POST` | `/system/projectNode` | `add_system_project_node` |
| `POST` | `/system/projectNode/batch` | `batch_add_system_project_node` |
| `PUT` | `/system/projectNode` | `edit_system_project_node` |
| `PUT` | `/system/projectNode/progress` | `update_project_node_progress` |
| `DELETE` | `/system/projectNode/{project_node_ids}` | `delete_system_project_node` |
| `GET` | `/system/projectNode/{project_node_id}` | `query_detail_system_project_node` |

### `purchase_order_controller`

- File: `module_admin/controller/purchase_order_controller.py`
- Prefix: `/purchase/order`
- Tags: `Purchase Management - Purchase Order`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/purchase/order/list` | `get_purchase_order_list` |
| `POST` | `/purchase/order` | `add_purchase_order` |
| `PUT` | `/purchase/order` | `edit_purchase_order` |
| `DELETE` | `/purchase/order/{purchase_order_ids}` | `delete_purchase_order` |
| `GET` | `/purchase/order/detail/list/{order_id}` | `get_purchase_order_detail_list` |
| `GET` | `/purchase/order/{purchase_order_id}` | `query_detail_purchase_order` |
| `PUT` | `/purchase/order/{purchase_order_id}/confirm` | `confirm_purchase_order` |

### `purchase_request_controller`

- File: `module_admin/controller/purchase_request_controller.py`
- Prefix: `/purchase/request`
- Tags: `采购管理-采购申请`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/purchase/request/list` | `get_purchase_request_list` |
| `POST` | `/purchase/request` | `add_purchase_request` |
| `PUT` | `/purchase/request` | `edit_purchase_request` |
| `DELETE` | `/purchase/request/{purchase_request_ids}` | `delete_purchase_request` |
| `GET` | `/purchase/request/{purchase_request_id}` | `query_detail_purchase_request` |
| `PUT` | `/purchase/request/approve/{purchase_request_id}` | `approve_purchase_request` |
| `PUT` | `/purchase/request/cancel/{purchase_request_id}` | `cancel_purchase_request` |

### `purchase_request_detail_controller`

- File: `module_admin/controller/purchase_request_detail_controller.py`
- Prefix: `/purchase/request/detail`
- Tags: `采购管理-采购申请详情`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/purchase/request/detail/list` | `get_purchase_request_detail_list` |
| `POST` | `/purchase/request/detail` | `add_purchase_request_detail` |
| `PUT` | `/purchase/request/detail` | `edit_purchase_request_detail` |
| `DELETE` | `/purchase/request/detail/{purchase_request_detail_ids}` | `delete_purchase_request_detail` |
| `GET` | `/purchase/request/detail/{purchase_request_detail_id}` | `query_detail_purchase_request_detail` |

### `repair_order_controller`

- File: `module_admin/controller/repair_order_controller.py`
- Prefix: `/system/repair`
- Tags: `异常管理-整修单管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/repair/list` | `get_system_repair_order_list` |
| `POST` | `/system/repair` | `add_system_repair_order` |
| `PUT` | `/system/repair` | `edit_system_repair_order` |
| `DELETE` | `/system/repair/{repair_order_ids}` | `delete_system_repair_order` |
| `GET` | `/system/repair/{repair_order_id}` | `query_detail_system_repair_order` |
| `GET` | `/system/repair/{repair_order_id}/flow` | `query_flow_system_repair_order` |
| `GET` | `/system/repair/attachment/preview` | `preview_repair_attachment` |
| `POST` | `/system/repair/{repair_order_id}/submit` | `submit_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/approve` | `approve_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/plan` | `submit_plan_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/plan/review` | `review_plan_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/progress` | `progress_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/acceptance/submit` | `submit_acceptance_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/acceptance/review` | `review_acceptance_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/complete` | `complete_system_repair_order` |
| `POST` | `/system/repair/{repair_order_id}/close` | `close_system_repair_order` |

### `role_controller`

- File: `module_admin/controller/role_controller.py`
- Prefix: `/system/role`
- Tags: `系统管理-角色管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/role/deptTree/{role_id}` | `get_system_role_dept_tree` |
| `GET` | `/system/role/list` | `get_system_role_list` |
| `POST` | `/system/role` | `add_system_role` |
| `PUT` | `/system/role` | `edit_system_role` |
| `PUT` | `/system/role/dataScope` | `edit_system_role_datascope` |
| `DELETE` | `/system/role/{role_ids}` | `delete_system_role` |
| `GET` | `/system/role/{role_id}` | `query_detail_system_role` |
| `POST` | `/system/role/export` | `export_system_role_list` |
| `PUT` | `/system/role/changeStatus` | `reset_system_role_status` |
| `GET` | `/system/role/authUser/allocatedList` | `get_system_allocated_user_list` |
| `GET` | `/system/role/authUser/unallocatedList` | `get_system_unallocated_user_list` |
| `PUT` | `/system/role/authUser/selectAll` | `add_system_role_user` |
| `PUT` | `/system/role/authUser/cancel` | `cancel_system_role_user` |
| `PUT` | `/system/role/authUser/cancelAll` | `batch_cancel_system_role_user` |

### `server_controller`

- File: `module_admin/controller/server_controller.py`
- Prefix: `/monitor/server`
- Tags: `系统监控-服务监控`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/monitor/server` | `get_monitor_server_info` |

### `skill_controller`

- File: `module_admin/controller/skill_controller.py`
- Prefix: `/system/skill`
- Tags: `主数据-技能管理`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/skill/list` | `list_skill` |
| `GET` | `/system/skill/{name}` | `get_skill` |
| `POST` | `/system/skill` | `add_skill` |
| `PUT` | `/system/skill` | `update_skill` |
| `DELETE` | `/system/skill/{ids}` | `delete_skill` |

### `trial_mold_controller`

- File: `module_admin/controller/trial_mold_controller.py`
- Prefix: `/trialMold`
- Tags: `交付管理-试模记录`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/trialMold/list` | `get_trial_mold_list` |
| `GET` | `/trialMold/{trial_id}` | `query_trial_mold_detail` |
| `POST` | `/trialMold` | `add_trial_mold` |
| `PUT` | `/trialMold` | `edit_trial_mold` |
| `PUT` | `/trialMold/{trial_id}/start` | `start_trial` |
| `PUT` | `/trialMold/{trial_id}/complete` | `complete_trial` |
| `DELETE` | `/trialMold/{trial_ids}` | `delete_trial_mold` |

### `trial_mold_controller`

- File: `module_admin/controller/trial_mold_controller.py`
- Prefix: `/delivery`
- Tags: `交付管理-交付记录`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/delivery/list` | `get_delivery_list` |
| `GET` | `/delivery/{delivery_id}` | `query_delivery_detail` |
| `POST` | `/delivery` | `add_delivery` |
| `PUT` | `/delivery` | `edit_delivery` |
| `PUT` | `/delivery/{delivery_id}/deliver` | `deliver` |
| `PUT` | `/delivery/{delivery_id}/receive` | `receive` |
| `DELETE` | `/delivery/{delivery_ids}` | `delete_delivery` |

### `unit_controller`

- File: `module_admin/controller/unit_controller.py`
- Prefix: `/system/unit`
- Tags: `往来单位管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/unit/list` | `get_system_unit_list` |
| `POST` | `/system/unit` | `add_system_unit` |
| `PUT` | `/system/unit` | `edit_system_unit` |
| `DELETE` | `/system/unit/{unit_ids}` | `delete_system_unit` |
| `GET` | `/system/unit/{unit_id}` | `query_detail_system_unit` |

### `user_controller`

- File: `module_admin/controller/user_controller.py`
- Prefix: `/system/user`
- Tags: `系统管理-用户管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/user/deptTree` | `get_system_dept_tree` |
| `GET` | `/system/user/list` | `get_system_user_list` |
| `POST` | `/system/user` | `add_system_user` |
| `PUT` | `/system/user` | `edit_system_user` |
| `DELETE` | `/system/user/{user_ids}` | `delete_system_user` |
| `PUT` | `/system/user/resetPwd` | `reset_system_user_pwd` |
| `PUT` | `/system/user/changeStatus` | `change_system_user_status` |
| `GET` | `/system/user/profile` | `query_detail_system_user_profile` |
| `GET` | `/system/user/{user_id}` | `query_detail_system_user` |
| `GET` | `/system/user/` | `query_detail_system_user` |
| `POST` | `/system/user/profile/avatar` | `change_system_user_profile_avatar` |
| `PUT` | `/system/user/profile` | `change_system_user_profile_info` |
| `PUT` | `/system/user/profile/updatePwd` | `reset_system_user_password` |
| `POST` | `/system/user/importData` | `batch_import_system_user` |
| `POST` | `/system/user/importTemplate` | `export_system_user_template` |
| `POST` | `/system/user/export` | `export_system_user_list` |
| `GET` | `/system/user/authRole/{user_id}` | `get_system_allocated_role_list` |
| `PUT` | `/system/user/authRole` | `update_system_role_user` |

### `user_work_time_controller`

- File: `module_admin/controller/user_work_time_controller.py`
- Prefix: `/system/userWorkTime`
- Tags: `系统管理-人员工作时间`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/userWorkTime/list` | `get_user_work_time_list` |
| `GET` | `/system/userWorkTime/byUser/{user_id}` | `get_user_work_time_by_user` |
| `GET` | `/system/userWorkTime/{work_time_id}` | `get_user_work_time_detail` |
| `POST` | `/system/userWorkTime` | `add_user_work_time` |
| `PUT` | `/system/userWorkTime` | `edit_user_work_time` |
| `DELETE` | `/system/userWorkTime/{work_time_ids}` | `delete_user_work_time` |

### `warehouse_controller`

- File: `module_admin/controller/warehouse_controller.py`
- Prefix: `/system/warehouse`
- Tags: `主数据-仓库管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/system/warehouse/list` | `get_system_warehouse_list` |
| `POST` | `/system/warehouse` | `add_system_warehouse` |
| `PUT` | `/system/warehouse` | `edit_system_warehouse` |
| `DELETE` | `/system/warehouse/{warehouse_ids}` | `delete_system_warehouse` |
| `GET` | `/system/warehouse/{warehouse_id}` | `query_detail_system_warehouse` |

### `work_order_controller`

- File: `module_admin/controller/work_order_controller.py`
- Prefix: `/production/workOrder`
- Tags: `生产管理-工单管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/production/workOrder/list` | `get_work_order_list` |
| `GET` | `/production/workOrder/pending/list` | `get_pending_schedule_work_order_list` |
| `POST` | `/production/workOrder` | `add_work_order` |
| `PUT` | `/production/workOrder` | `edit_work_order` |
| `DELETE` | `/production/workOrder/{work_order_ids}` | `delete_work_order` |
| `GET` | `/production/workOrder/candidates` | `get_work_order_candidates` |
| `POST` | `/production/workOrder/generate` | `generate_work_order` |
| `POST` | `/production/workOrder/schedule/writeback` | `writeback_schedule` |
| `POST` | `/production/workOrder/schedule/fail` | `writeback_schedule_failure` |
| `POST` | `/production/workOrder/abnormal/repair` | `create_repair_from_work_order` |
| `GET` | `/production/workOrder/{work_order_id}/design-impact` | `analyze_design_change_impact_by_work_order` |
| `POST` | `/production/workOrder/design-impact/mark` | `mark_design_change_impact` |
| `POST` | `/production/workOrder/rework/create` | `create_rework_work_order` |
| `POST` | `/production/workOrder/reschedule/request` | `submit_reschedule_request` |
| `POST` | `/production/workOrder/reschedule/handle` | `handle_reschedule_request` |
| `GET` | `/production/workOrder/{work_order_id}` | `query_detail_work_order` |

### `work_report_controller`

- File: `module_admin/controller/work_report_controller.py`
- Prefix: `/production/workReport`
- Tags: `生产管理-工单报工`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/production/workReport/list` | `get_work_report_list` |
| `POST` | `/production/workReport` | `add_work_report` |
| `DELETE` | `/production/workReport/{work_report_ids}` | `delete_work_report` |
| `GET` | `/production/workReport/{work_report_id}` | `query_detail_work_report` |

### `workflow_controller`

- File: `module_admin/controller/workflow_controller.py`
- Prefix: `/workflow`
- Tags: `审批管理`
- Auth: `none`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/workflow/process/list` | `list_process_definition` |
| `GET` | `/workflow/process/{process_id}` | `get_process_definition` |
| `POST` | `/workflow/process` | `add_process_definition` |
| `PUT` | `/workflow/process` | `update_process_definition` |
| `DELETE` | `/workflow/process` | `delete_process_definition` |
| `POST` | `/workflow/start` | `start_process` |
| `POST` | `/workflow/approve` | `approve` |
| `POST` | `/workflow/cancel/{instance_id}` | `cancel_process` |
| `GET` | `/workflow/myTodo` | `get_my_todo_list` |
| `GET` | `/workflow/myApplication` | `get_my_application_list` |
| `GET` | `/workflow/records/{instance_id}` | `get_approval_records` |
| `GET` | `/workflow/instance/{instance_id}` | `get_process_instance_detail` |

## module_ai

### `ai_chat_controller`

- File: `module_ai/controller/ai_chat_controller.py`
- Prefix: `/ai/chat`
- Tags: `AI管理-AI对话`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `POST` | `/ai/chat/send` | `send_chat_message` |
| `POST` | `/ai/chat/attachment/upload` | `upload_chat_attachment` |
| `GET` | `/ai/chat/config` | `get_user_chat_config` |
| `PUT` | `/ai/chat/config` | `save_user_chat_config` |
| `POST` | `/ai/chat/session/{session_id}/interaction/complete` | `complete_chat_interaction` |
| `GET` | `/ai/chat/session/list` | `get_chat_session_list` |
| `DELETE` | `/ai/chat/session/{session_id}` | `delete_chat_session` |
| `GET` | `/ai/chat/session/{session_id}` | `get_chat_session_detail` |
| `DELETE` | `/ai/chat/session/{session_id}/message/{message_id}` | `delete_chat_message` |
| `POST` | `/ai/chat/cancel` | `cancel_chat_run` |

### `ai_model_controller`

- File: `module_ai/controller/ai_model_controller.py`
- Prefix: `/ai/model`
- Tags: `AI管理-模型管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/ai/model/list` | `get_ai_model_list` |
| `GET` | `/ai/model/all` | `get_ai_model_all` |
| `POST` | `/ai/model` | `add_ai_model` |
| `PUT` | `/ai/model` | `edit_ai_model` |
| `DELETE` | `/ai/model/{model_ids}` | `delete_ai_model` |
| `GET` | `/ai/model/{model_id}` | `get_ai_model_detail` |

### `ai_skill_controller`

- File: `module_ai/controller/ai_skill_controller.py`
- Prefix: `/ai/skill`
- Tags: `AI管理-技能管理`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/ai/skill/list` | `get_ai_skill_list` |
| `GET` | `/ai/skill/all` | `get_ai_skill_all` |
| `POST` | `/ai/skill` | `add_ai_skill` |
| `PUT` | `/ai/skill` | `edit_ai_skill` |
| `DELETE` | `/ai/skill/{skill_ids}` | `delete_ai_skill` |
| `GET` | `/ai/skill/{skill_id}` | `get_ai_skill_detail` |

## module_generator

### `gen_controller`

- File: `module_generator/controller/gen_controller.py`
- Prefix: `/tool/gen`
- Tags: `代码生成`
- Auth: `login required`

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/tool/gen/list` | `get_gen_table_list` |
| `GET` | `/tool/gen/db/list` | `get_gen_db_table_list` |
| `POST` | `/tool/gen/importTable` | `import_gen_table` |
| `PUT` | `/tool/gen` | `edit_gen_table` |
| `DELETE` | `/tool/gen/{table_ids}` | `delete_gen_table` |
| `POST` | `/tool/gen/createTable` | `create_table` |
| `GET` | `/tool/gen/batchGenCode` | `batch_gen_code` |
| `GET` | `/tool/gen/genCode/{table_name}` | `gen_code_local` |
| `GET` | `/tool/gen/{table_id}` | `query_detail_gen_table` |
| `GET` | `/tool/gen/preview/{table_id}` | `preview_code` |
| `GET` | `/tool/gen/synchDb/{table_name}` | `sync_db` |
