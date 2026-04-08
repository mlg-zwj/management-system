BEGIN;

-- UT-202604 full process seed

DELETE FROM material_batch WHERE id IN (920451,920452,920453,920454,920455,920456,920457,920458);
DELETE FROM bom WHERE id IN (921201,921202,921203,921204,921205,921206,921207,921208,921209,921210,921211,921212,921213,921214,921215,921216);
DELETE FROM part WHERE id IN (921101,921102,921103,921104,921105,921106,921107,921108,921109,921110,921111,921112,921113,921114);
DELETE FROM mold WHERE id IN (921001,921002,921003);
DELETE FROM project_node WHERE id IN (920911,920912,920913,920914,920915,920916);
DELETE FROM project WHERE id IN (920901);
DELETE FROM contract WHERE id IN (920801);
DELETE FROM equipment_operation WHERE id IN (920711,920712,920713,920714);
DELETE FROM equipment WHERE id IN (920701,920702);
DELETE FROM process_operation WHERE id IN (920611,920612,920613,920614,920615,920616,920617,920618,920619,920620,920621,920622,920623,920624,920625,920626,920627,920628,920629,920630,920631,920632,920633,920634,920635,920636,920637,920638,920639,920640,920641,920642,920643,920644,920645,920646,920647,920648,920649,920650,920651,920652,920653,920654);
DELETE FROM process WHERE id IN (920601,920602,920603,920604,920605,920606,920607,920608,920609,920610,920611,920612);
DELETE FROM operation WHERE id IN (920501,920502,920503,920504,920505,920506,920507);
DELETE FROM material WHERE id IN (920401,920402,920403,920404,920405,920406,920407,920408);
DELETE FROM warehouse WHERE id IN (920301);
DELETE FROM partner WHERE id IN (920201,920202,920203);
DELETE FROM sys_user WHERE user_id IN (920101,920102,920103,920104,920105,920106,920107);
DELETE FROM sys_dept WHERE dept_id IN (920001,920002,920003,920004,920005,920006,920007);

INSERT INTO sys_dept (dept_id,parent_id,ancestors,dept_name,order_num,leader,phone,email,status,del_flag,create_by,create_time) VALUES
(920001,0,'0','UT-业务部',1,'测试业务主管','13800000001','sales-ut@example.com','0','0','codex','2026-04-02 09:00:00'),
(920002,0,'0','UT-采购部',2,'测试采购主管','13800000002','purchase-ut@example.com','0','0','codex','2026-04-02 09:00:00'),
(920003,0,'0','UT-生产部',3,'测试生产主管','13800000003','prod-ut@example.com','0','0','codex','2026-04-02 09:00:00'),
(920004,0,'0','UT-设计部',4,'测试设计主管','13800000004','design-ut@example.com','0','0','codex','2026-04-02 09:00:00'),
(920005,0,'0','UT-组装部',5,'测试组装主管','13800000005','assembly-ut@example.com','0','0','codex','2026-04-02 09:00:00'),
(920006,0,'0','UT-试模部',6,'测试试模主管','13800000006','trial-ut@example.com','0','0','codex','2026-04-02 09:00:00'),
(920007,0,'0','UT-质检部',7,'测试质检主管','13800000007','qa-ut@example.com','0','0','codex','2026-04-02 09:00:00');

INSERT INTO sys_user (user_id,dept_id,user_name,nick_name,user_type,email,phonenumber,sex,password,status,del_flag,create_by,create_time,remark) VALUES
(920101,920001,'ut_sales','测试业务员','00','ut_sales@example.com','13800010001','0','','0','0','codex','2026-04-02 09:05:00','UT-202604'),
(920102,920002,'ut_purchase','测试采购员','00','ut_purchase@example.com','13800010002','0','','0','0','codex','2026-04-02 09:05:00','UT-202604'),
(920103,920003,'ut_prod','测试生产员','00','ut_prod@example.com','13800010003','0','','0','0','codex','2026-04-02 09:05:00','UT-202604'),
(920104,920004,'ut_design','测试设计员','00','ut_design@example.com','13800010004','0','','0','0','codex','2026-04-02 09:05:00','UT-202604'),
(920105,920005,'ut_assembly','测试组装员','00','ut_assembly@example.com','13800010005','0','','0','0','codex','2026-04-02 09:05:00','UT-202604'),
(920106,920006,'ut_trial','测试试模员','00','ut_trial@example.com','13800010006','0','','0','0','codex','2026-04-02 09:05:00','UT-202604'),
(920107,920007,'ut_qa','测试质检员','00','ut_qa@example.com','13800010007','0','','0','0','codex','2026-04-02 09:05:00','UT-202604');

INSERT INTO partner (id,partner_code,partner_name,partner_type,contact_name,contact_phone,payment_terms,status,remark,created_at,updated_at,is_deleted,created_by,updated_by) VALUES
(920201,'CUS-UT-202604','UT华东家电客户',1,'王客户','13900000001','月结30天','active','UT客户','2026-04-02 09:10:00','2026-04-02 09:10:00',0,920101,920101),
(920202,'SUP-UT-202604','UT精密钢材供应商',2,'李供应','13900000002','货到30天','active','UT供应商','2026-04-02 09:10:00','2026-04-02 09:10:00',0,920102,920102),
(920203,'OUT-UT-202604','UT外协加工厂',3,'周外协','13900000003','货到45天','active','UT外协','2026-04-02 09:10:00','2026-04-02 09:10:00',0,920102,920102);

INSERT INTO warehouse (id,warehouse_no,warehouse_name,warehouse_type,location,manager_id,manager_name,phone,status,remark,created_at,updated_at,is_deleted,created_by,updated_by) VALUES
(920301,'WH-UT-RAW-01','UT原材料仓',1,'一楼东侧原材料区',920102,'测试采购员','13800010002',1,'UT仓库','2026-04-02 09:15:00','2026-04-02 09:15:00',0,920102,920102);

INSERT INTO material (id,material_no,material_name,category,specification,unit,unit_price,stock_quantity,safety_stock,supplier_id,supplier_name,remark,created_by,created_at,updated_at,is_deleted) VALUES
(920401,'MAT-UT-718H','718H钢材','钢材','300x400x80','KG',32.50,120.000,20.000,920202,'UT精密钢材供应商','主钢材',920102,'2026-04-02 09:20:00','2026-04-02 09:20:00',0),
(920402,'MAT-UT-D20','导柱D20','标准件','D20x150','PCS',18.00,2.000,4.000,920202,'UT精密钢材供应商','导柱',920102,'2026-04-02 09:20:00','2026-04-02 09:20:00',0),
(920403,'MAT-UT-M8','内六角螺丝M8','标准件','M8x20','PCS',0.80,500.000,100.000,920202,'UT精密钢材供应商','螺丝',920102,'2026-04-02 09:20:00','2026-04-02 09:20:00',0),
(920404,'MAT-UT-CU','纯铜电极料','铜材','Cu-Block','KG',78.00,3.000,5.000,920202,'UT精密钢材供应商','铜料',920102,'2026-04-02 09:20:00','2026-04-02 09:20:00',0);

INSERT INTO material (id,material_no,material_name,category,specification,unit,unit_price,stock_quantity,safety_stock,supplier_id,supplier_name,remark,created_by,created_at,updated_at,is_deleted) VALUES
(920405,'MAT-M260040-718H','718H预硬钢','钢材','300x200x80','KG',36.00,260.000,40.000,920202,'UT精密钢材供应商','M260040.P3 模具钢备料',920102,'2026-04-02 09:21:00','2026-04-02 09:21:00',0),
(920406,'MAT-M260040-CU','电极铜料','铜材','Cu-Block','KG',82.00,18.000,5.000,920202,'UT精密钢材供应商','M260040.P3 电极铜料',920102,'2026-04-02 09:21:00','2026-04-02 09:21:00',0),
(920407,'MAT-M260040-SKD11','SKD11模块料','钢材','200x120x60','KG',41.50,95.000,20.000,920202,'UT精密钢材供应商','M260040.P3 耐磨件备料',920102,'2026-04-02 09:21:00','2026-04-02 09:21:00',0),
(920408,'MAT-M260040-M8','内六角螺丝M8','标准件','M8x20','PCS',0.85,1200.000,200.000,920202,'UT精密钢材供应商','M260040.P3 紧固件',920102,'2026-04-02 09:21:00','2026-04-02 09:21:00',0);

INSERT INTO material_batch (id,batch_no,material_id,material_no,material_name,specification,unit,quantity,remaining_quantity,unit_price,partner_id,partner_name,supplier_batch_no,inbound_id,inbound_no,production_date,expiry_date,warehouse,location,status,remark,created_at,updated_at) VALUES
(920451,'OPEN-UT-718H-01',920401,'MAT-UT-718H','718H钢材','300x400x80','KG',120.000,120.000,32.50,920202,'UT精密钢材供应商','OPEN-718H-01',NULL,NULL,'2026-03-20 00:00:00',NULL,'UT原材料仓','A-01','available','期初库存','2026-04-02 09:22:00','2026-04-02 09:22:00'),
(920452,'OPEN-UT-D20-01',920402,'MAT-UT-D20','导柱D20','D20x150','PCS',2.000,2.000,18.00,920202,'UT精密钢材供应商','OPEN-D20-01',NULL,NULL,'2026-03-20 00:00:00',NULL,'UT原材料仓','B-01','available','期初库存','2026-04-02 09:22:00','2026-04-02 09:22:00'),
(920453,'OPEN-UT-M8-01',920403,'MAT-UT-M8','内六角螺丝M8','M8x20','PCS',500.000,500.000,0.80,920202,'UT精密钢材供应商','OPEN-M8-01',NULL,NULL,'2026-03-20 00:00:00',NULL,'UT原材料仓','C-01','available','期初库存','2026-04-02 09:22:00','2026-04-02 09:22:00'),
(920454,'OPEN-UT-CU-01',920404,'MAT-UT-CU','纯铜电极料','Cu-Block','KG',3.000,3.000,78.00,920202,'UT精密钢材供应商','OPEN-CU-01',NULL,NULL,'2026-03-20 00:00:00',NULL,'UT原材料仓','D-01','available','期初库存','2026-04-02 09:22:00','2026-04-02 09:22:00');

INSERT INTO operation (id,operation_no,operation_name,hours,is_outsourceable,workstation,equipment_code,quality_std,description,created_at,updated_at,is_deleted) VALUES
(920501,'OP-UT-001','粗加工',6.00,0,'CNC工位','EQ-UT-CNC-01','尺寸留量控制','UT测试用粗加工工序','2026-04-02 09:30:00','2026-04-02 09:30:00',0),
(920502,'OP-UT-002','精加工',4.00,0,'CNC精修工位','EQ-UT-CNC-01','终尺寸控制','UT测试用精加工工序','2026-04-02 09:30:00','2026-04-02 09:30:00',0),
(920503,'OP-UT-003','EDM放电',3.00,0,'EDM工位','EQ-UT-EDM-01','放电面纹控制','UT测试用放电工序','2026-04-02 09:30:00','2026-04-02 09:30:00',0);

INSERT INTO material_batch (id,batch_no,material_id,material_no,material_name,specification,unit,quantity,remaining_quantity,unit_price,partner_id,partner_name,supplier_batch_no,inbound_id,inbound_no,production_date,expiry_date,warehouse,location,status,remark,created_at,updated_at) VALUES
(920455,'OPEN-M260040-718H-01',920405,'MAT-M260040-718H','718H预硬钢','300x200x80','KG',260.000,260.000,36.00,920202,'UT精密钢材供应商','M260040-718H-01',NULL,NULL,'2026-03-25 00:00:00',NULL,'UT原材料仓','E-01','available','M260040.P3 钢材批次','2026-04-02 09:23:00','2026-04-02 09:23:00'),
(920456,'OPEN-M260040-CU-01',920406,'MAT-M260040-CU','电极铜料','Cu-Block','KG',18.000,18.000,82.00,920202,'UT精密钢材供应商','M260040-CU-01',NULL,NULL,'2026-03-25 00:00:00',NULL,'UT原材料仓','E-02','available','M260040.P3 铜料批次','2026-04-02 09:23:00','2026-04-02 09:23:00'),
(920457,'OPEN-M260040-SKD11-01',920407,'MAT-M260040-SKD11','SKD11模块料','200x120x60','KG',95.000,95.000,41.50,920202,'UT精密钢材供应商','M260040-SKD11-01',NULL,NULL,'2026-03-25 00:00:00',NULL,'UT原材料仓','E-03','available','M260040.P3 耐磨件材料批次','2026-04-02 09:23:00','2026-04-02 09:23:00'),
(920458,'OPEN-M260040-M8-01',920408,'MAT-M260040-M8','内六角螺丝M8','M8x20','PCS',1200.000,1200.000,0.85,920202,'UT精密钢材供应商','M260040-M8-01',NULL,NULL,'2026-03-25 00:00:00',NULL,'UT原材料仓','E-04','available','M260040.P3 紧固件批次','2026-04-02 09:23:00','2026-04-02 09:23:00');

INSERT INTO operation (id,operation_no,operation_name,hours,is_outsourceable,workstation,equipment_code,quality_std,description,created_at,updated_at,is_deleted) VALUES
(920504,'OP-UT-004','CNC开粗',4.00,0,'CNC工位','EQ-UT-CNC-01','粗加工余量控制','UT P3 零件 CNC 开粗','2026-04-02 09:31:00','2026-04-02 09:31:00',0),
(920505,'OP-UT-005','CNC精铣',6.00,0,'CNC精修工位','EQ-UT-CNC-01','精加工尺寸控制','UT P3 零件 CNC 精铣','2026-04-02 09:31:00','2026-04-02 09:31:00',0),
(920506,'OP-UT-006','大水磨',3.00,0,'大水磨工位',NULL,'磨削平面精度控制','UT P3 零件大水磨','2026-04-02 09:31:00','2026-04-02 09:31:00',0),
(920507,'OP-UT-007','小磨床',2.00,0,'小磨床工位',NULL,'小磨床精修控制','UT P3 零件小磨床','2026-04-02 09:31:00','2026-04-02 09:31:00',0);

INSERT INTO process (id,process_no,process_name,is_standard,version,total_hours,description,created_at,updated_at,is_deleted) VALUES
(920601,'PR-UT-001','UT镶件标准工艺',1,'V1.0',10.00,'粗加工 -> 精加工','2026-04-02 09:35:00','2026-04-02 09:35:00',0),
(920602,'PR-UT-002','UT滑块标准工艺',1,'V1.0',8.00,'粗加工 -> EDM放电','2026-04-02 09:35:00','2026-04-02 09:35:00',0);

INSERT INTO process (id,process_no,process_name,is_standard,version,total_hours,description,created_at,updated_at,is_deleted) VALUES
(920603,'PR-M260040-P3-001','M260040.P3-凹模-053工艺',0,'V1.0',4.00,'CNC开粗 -> CNC精铣 -> 大水磨 -> 小磨床','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920604,'PR-M260040-P3-002','M260040.P3-成型块-042工艺',0,'V1.0',19.20,'小磨床 -> 大水磨 -> CNC精铣 -> CNC开粗','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920605,'PR-M260040-P3-003','M260040.P3-冲头-031工艺',0,'V1.0',21.60,'小磨床 -> 大水磨 -> CNC开粗 -> CNC精铣','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920606,'PR-M260040-P3-004','M260040.P3-嵌件-016工艺',0,'V1.0',14.50,'小磨床 -> CNC开粗 -> 大水磨 -> CNC精铣','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920607,'PR-M260040-P3-005','M260040.P3-凸模-055工艺',0,'V1.0',13.30,'小磨床 -> 大水磨 -> CNC精铣 -> CNC开粗','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920608,'PR-M260040-P3-006','M260040.P3-脱料板-068工艺',0,'V1.0',16.50,'小磨床 -> 大水磨 -> CNC开粗 -> CNC精铣','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920609,'PR-M260040-P3-007','M260040.P3-斜导柱-056工艺',0,'V1.0',23.80,'小磨床 -> 大水磨 -> CNC精铣 -> CNC开粗','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920610,'PR-M260040-P3-008','M260040.P3-斜楔-027工艺',0,'V1.0',16.50,'小磨床 -> 大水磨 -> CNC精铣 -> CNC开粗','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920611,'PR-M260040-P3-009','M260040.P3-斜楔-038工艺',0,'V1.0',16.50,'小磨床 -> CNC开粗 -> 大水磨 -> CNC精铣','2026-04-02 09:37:00','2026-04-02 09:37:00',0),
(920612,'PR-M260040-P3-010','M260040.P3-型腔-005工艺',0,'V1.0',9.20,'小磨床 -> CNC开粗 -> 大水磨 -> CNC精铣','2026-04-02 09:37:00','2026-04-02 09:37:00',0);

INSERT INTO process_operation (id,process_id,operation_id,sequence,hours,is_outsourceable,workstation,equipment_type_id,jigs_tools,quality_std,description,created_at,updated_at,is_deleted) VALUES
(920611,920601,920501,1,6.00,0,'CNC工位',NULL,'平口钳','尺寸留量控制','镶件工艺第一道','2026-04-02 09:36:00','2026-04-02 09:36:00',0),
(920612,920601,920502,2,4.00,0,'CNC精修工位',NULL,'精密治具','终尺寸控制','镶件工艺第二道','2026-04-02 09:36:00','2026-04-02 09:36:00',0),
(920613,920602,920501,1,5.00,0,'CNC工位',NULL,'平口钳','预留放电余量','滑块工艺第一道','2026-04-02 09:36:00','2026-04-02 09:36:00',0),
(920614,920602,920503,2,3.00,0,'EDM工位',NULL,'铜公夹具','放电面纹控制','滑块工艺第二道','2026-04-02 09:36:00','2026-04-02 09:36:00',0);

INSERT INTO process_operation (id,process_id,operation_id,sequence,hours,is_outsourceable,workstation,equipment_type_id,jigs_tools,quality_std,description,created_at,updated_at,is_deleted) VALUES
(920615,920603,920504,1,1.00,0,'CNC工位',NULL,NULL,NULL,'UT P3 凹模 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920616,920603,920505,2,1.00,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 凹模 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920617,920603,920506,3,1.00,0,'大水磨工位',NULL,NULL,NULL,'UT P3 凹模 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920618,920603,920507,4,1.00,0,'小磨床工位',NULL,NULL,NULL,'UT P3 凹模 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920619,920604,920507,1,2.00,0,'小磨床工位',NULL,NULL,NULL,'UT P3 成型块 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920620,920604,920506,2,1.50,0,'大水磨工位',NULL,NULL,NULL,'UT P3 成型块 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920621,920604,920505,3,11.10,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 成型块 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920622,920604,920504,4,4.60,0,'CNC工位',NULL,NULL,NULL,'UT P3 成型块 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920623,920605,920507,1,1.80,0,'小磨床工位',NULL,NULL,NULL,'UT P3 冲头 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920624,920605,920506,2,3.20,0,'大水磨工位',NULL,NULL,NULL,'UT P3 冲头 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920625,920605,920504,3,4.90,0,'CNC工位',NULL,NULL,NULL,'UT P3 冲头 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920626,920605,920505,4,11.70,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 冲头 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920627,920606,920507,1,0.90,0,'小磨床工位',NULL,NULL,NULL,'UT P3 嵌件 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920628,920606,920504,2,4.60,0,'CNC工位',NULL,NULL,NULL,'UT P3 嵌件 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920629,920606,920506,3,2.30,0,'大水磨工位',NULL,NULL,NULL,'UT P3 嵌件 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920630,920606,920505,4,6.70,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 嵌件 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920631,920607,920507,1,2.50,0,'小磨床工位',NULL,NULL,NULL,'UT P3 凸模 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920632,920607,920506,2,3.30,0,'大水磨工位',NULL,NULL,NULL,'UT P3 凸模 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920633,920607,920505,3,5.10,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 凸模 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920634,920607,920504,4,2.40,0,'CNC工位',NULL,NULL,NULL,'UT P3 凸模 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920635,920608,920507,1,0.80,0,'小磨床工位',NULL,NULL,NULL,'UT P3 脱料板 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920636,920608,920506,2,3.20,0,'大水磨工位',NULL,NULL,NULL,'UT P3 脱料板 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920637,920608,920504,3,5.10,0,'CNC工位',NULL,NULL,NULL,'UT P3 脱料板 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920638,920608,920505,4,7.40,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 脱料板 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920639,920609,920507,1,2.20,0,'小磨床工位',NULL,NULL,NULL,'UT P3 斜导柱 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920640,920609,920506,2,3.20,0,'大水磨工位',NULL,NULL,NULL,'UT P3 斜导柱 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920641,920609,920505,3,11.20,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 斜导柱 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920642,920609,920504,4,7.20,0,'CNC工位',NULL,NULL,NULL,'UT P3 斜导柱 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920643,920610,920507,1,2.80,0,'小磨床工位',NULL,NULL,NULL,'UT P3 斜楔027 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920644,920610,920506,2,2.60,0,'大水磨工位',NULL,NULL,NULL,'UT P3 斜楔027 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920645,920610,920505,3,8.60,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 斜楔027 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920646,920610,920504,4,2.50,0,'CNC工位',NULL,NULL,NULL,'UT P3 斜楔027 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920647,920611,920507,1,2.80,0,'小磨床工位',NULL,NULL,NULL,'UT P3 斜楔038 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920648,920611,920504,2,5.10,0,'CNC工位',NULL,NULL,NULL,'UT P3 斜楔038 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920649,920611,920506,3,2.70,0,'大水磨工位',NULL,NULL,NULL,'UT P3 斜楔038 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920650,920611,920505,4,5.90,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 斜楔038 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920651,920612,920507,1,1.20,0,'小磨床工位',NULL,NULL,NULL,'UT P3 型腔 小磨床','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920652,920612,920504,2,1.00,0,'CNC工位',NULL,NULL,NULL,'UT P3 型腔 CNC开粗','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920653,920612,920506,3,2.40,0,'大水磨工位',NULL,NULL,NULL,'UT P3 型腔 大水磨','2026-04-02 09:38:00','2026-04-02 09:38:00',0),
(920654,920612,920505,4,4.60,0,'CNC精修工位',NULL,NULL,NULL,'UT P3 型腔 CNC精铣','2026-04-02 09:38:00','2026-04-02 09:38:00',0);

INSERT INTO equipment (id,equipment_code,equipment_name,resource_group,capacity,production_capacity,status,created_by,created_at,updated_at,remark,is_deleted,updated_by,category,brand,system_software,travel_range,model,department,commission_year_month,machining_accuracy,machining_range) VALUES
(920701,'EQ-UT-CNC-01','UT立式加工中心','UT-CNC','1机1件','10h/日',1,920103,'2026-04-02 09:40:00','2026-04-02 09:40:00','主加工设备',0,920103,'加工中心','Fanuc','Fanuc 31i','800x500x500','VMC-850','UT-生产部','2024-01','0.01mm','镶件/滑块'),
(920702,'EQ-UT-EDM-01','UT镜面放电机','UT-EDM','1机1件','8h/日',1,920103,'2026-04-02 09:40:00','2026-04-02 09:40:00','放电设备',0,920103,'放电机','Sodick','LN2W','400x300x250','AD30L','UT-生产部','2024-06','0.005mm','放电加工');

INSERT INTO equipment_operation (id,equipment_id,operation_id,is_supported,processing_time,efficiency,setup_time,max_batch_size,notes,created_at,updated_at,is_deleted,created_by,updated_by) VALUES
(920711,920701,920501,1,360,1.00,20,1,'粗加工支持','2026-04-02 09:42:00','2026-04-02 09:42:00',0,920103,920103),
(920712,920701,920502,1,240,1.00,15,1,'精加工支持','2026-04-02 09:42:00','2026-04-02 09:42:00',0,920103,920103),
(920713,920702,920503,1,180,1.00,10,1,'EDM支持','2026-04-02 09:42:00','2026-04-02 09:42:00',0,920103,920103),
(920714,920702,920501,0,0,1.00,0,0,'不支持粗加工，仅用于映射完整性测试','2026-04-02 09:42:00','2026-04-02 09:42:00',0,920103,920103);

INSERT INTO contract (id,contract_no,contract_name,contract_type,supplier_id,supplier_name,contract_amount,sign_date,priority,delivery_method,effective_date,earliest_delivery_date,latest_delivery_date,status,file_url,created_by,created_by_name,created_at,updated_at,remark,is_deleted) VALUES
(920801,'HT-UT-202604-001','UT冰箱门板模具项目合同',1,920201,'UT华东家电客户',480000.00,'2026-04-01 10:00:00',2,1,'2026-04-01 10:00:00','2026-04-25 00:00:00','2026-05-15 00:00:00',1,NULL,920101,'测试业务员','2026-04-01 10:00:00','2026-04-02 09:50:00','UT-202604 全流程测试合同',0);

INSERT INTO project (id,project_no,project_name,project_type,contract_id,contract_no,is_outsourcing,outsource_type,status,start_date,end_date,production_end_date,actual_end_date,created_by,created_at,updated_by,updated_at,remark,is_deleted) VALUES
(920901,'M260040','UT冰箱门板试制项目',1,920801,'HT-UT-202604-001',0,NULL,2,'2026-04-02 08:30:00','2026-05-15 18:00:00',NULL,NULL,920101,'2026-04-02 08:30:00',920101,'2026-04-02 09:55:00','一主一异常两条测试线',0);

INSERT INTO project_node (id,project_id,node_code,node_name,node_type,department_id,assignee_id,plan_start_date,plan_end_date,actual_start_date,actual_end_date,status,progress,sort_order,remark,created_at,updated_at,is_deleted,created_by,updated_by) VALUES
(920911,920901,'DESIGN','设计','设计',920004,920104,'2026-04-02 08:30:00','2026-04-04 18:00:00','2026-04-02 08:30:00','2026-04-03 18:00:00',2,100,1,'已完成基础设计','2026-04-02 09:56:00','2026-04-02 09:56:00',0,920104,920104),
(920912,920901,'PURCHASE','采购','采购',920002,920102,'2026-04-04 09:00:00','2026-04-10 18:00:00','2026-04-04 09:00:00',NULL,1,30,2,'M-UT-202604-01 存在缺料待采购','2026-04-02 09:56:00','2026-04-02 09:56:00',0,920102,920102),
(920913,920901,'MACHINING','加工','加工',920003,920103,'2026-04-06 09:00:00','2026-04-20 18:00:00',NULL,NULL,0,0,3,'待排产/待工单','2026-04-02 09:56:00','2026-04-02 09:56:00',0,920103,920103),
(920914,920901,'ASSEMBLY','组装','组装',920005,920105,'2026-04-18 09:00:00','2026-04-25 18:00:00',NULL,NULL,0,0,4,'待零件齐套后进入','2026-04-02 09:56:00','2026-04-02 09:56:00',0,920105,920105),
(920915,920901,'TRIAL','试模','试模',920006,920106,'2026-04-22 09:00:00','2026-05-05 18:00:00',NULL,NULL,0,0,5,'待组装完成后进入','2026-04-02 09:56:00','2026-04-02 09:56:00',0,920106,920106),
(920916,920901,'DELIVERY','交付','交付',920007,920107,'2026-05-06 09:00:00','2026-05-15 18:00:00',NULL,NULL,0,0,6,'待试模通过后进入','2026-04-02 09:56:00','2026-04-02 09:56:00',0,920107,920107);

INSERT INTO mold (id,mold_no,mold_name,project_id,mold_type,cavity_num,material,weight,dimension,drawing_no,drawing_version,quantity,completed_quantity,material_complete,part_complete,material_complete_date,part_complete_date,status,planned_start_time,planned_end_time,actual_end_time,production_end_time,priority,assembly_status,is_complete,is_outsourced,outsource_status,outsource_supplier_id,outsource_supplier_name,outsource_id,description,created_at,updated_at,is_deleted,created_by,updated_by,project_no,trial_status,trial_count,trial_date,trial_result) VALUES
(921001,'M-UT-202604-01','UT冰箱左门板模具',920901,'注塑模',1,'718H',580.00,'1200x800x650','DWG-UT-L-01','A',1,0,0,0,NULL,NULL,'designing','2026-04-06 09:00:00','2026-04-28 18:00:00',NULL,NULL,3,0,0,0,NULL,NULL,NULL,NULL,'主线模具，先缺料后采购','2026-04-02 10:05:00','2026-04-02 10:05:00',0,920104,920104,'M260040',0,0,NULL,NULL),
(921002,'M-UT-202604-02','UT冰箱右门板模具',920901,'注塑模',1,'718H',560.00,'1180x780x640','DWG-UT-R-01','A',1,0,1,0,'2026-04-02 10:00:00',NULL,'machining','2026-04-06 09:00:00','2026-04-30 18:00:00',NULL,NULL,2,0,1,0,NULL,NULL,NULL,NULL,'异常分支模具，直接可排产','2026-04-02 10:05:00','2026-04-02 10:05:00',0,920104,920104,'M260040',0,0,NULL,NULL);

INSERT INTO mold (id,mold_no,mold_name,project_id,mold_type,cavity_num,material,weight,dimension,drawing_no,drawing_version,quantity,completed_quantity,material_complete,part_complete,material_complete_date,part_complete_date,status,planned_start_time,planned_end_time,actual_end_time,production_end_time,priority,assembly_status,is_complete,is_outsourced,outsource_status,outsource_supplier_id,outsource_supplier_name,outsource_id,description,created_at,updated_at,is_deleted,created_by,updated_by,project_no,trial_status,trial_count,trial_date,trial_result) VALUES
(921003,'M260040.P3','M260040.P3零件模具',920901,'注塑模',1,'718H',420.00,'900x650x520','DWG-M260040-P3-01','A',1,0,1,0,'2026-04-07 18:00:00',NULL,'machining','2026-04-08 09:00:00','2026-04-10 18:00:00',NULL,NULL,1,0,0,0,NULL,NULL,NULL,NULL,'在现有项目下补充 M260040.P3 零件与工序样例数据','2026-04-02 10:12:00','2026-04-02 10:12:00',0,920104,920104,'M260040',0,0,NULL,NULL);

INSERT INTO part (id,part_no,part_name,mold_id,process_id,process_name,category,material,weight,dimension,drawing_no,drawing_version,hardness,surface_treatment,created_at,updated_at,length,width,height,quantity,completed_quantity,status,is_deleted,created_by,updated_by,mold_no) VALUES
(921101,'PART-UT-202604-01','UT左门板前模仁',921001,'920601','UT镶件标准工艺','模仁','718H',42.50,'300x220x80','P-DWG-UT-L-01','A','HRC48','氮化','2026-04-02 10:10:00','2026-04-02 10:10:00',300.00,220.00,80.00,1,0,'pending',0,920104,920104,'M-UT-202604-01'),
(921102,'PART-UT-202604-02','UT左门板动模仁',921001,'920601','UT镶件标准工艺','模仁','718H',39.00,'280x210x75','P-DWG-UT-L-02','A','HRC48','氮化','2026-04-02 10:10:00','2026-04-02 10:10:00',280.00,210.00,75.00,1,0,'pending',0,920104,920104,'M-UT-202604-01'),
(921103,'PART-UT-202604-03','UT右门板滑块A',921002,'920602','UT滑块标准工艺','滑块','718H',18.00,'180x80x60','P-DWG-UT-R-01','A','HRC50','抛光','2026-04-02 10:10:00','2026-04-02 10:10:00',180.00,80.00,60.00,1,0,'pending',0,920104,920104,'M-UT-202604-02'),
(921104,'PART-UT-202604-04','UT右门板滑块B',921002,'920602','UT滑块标准工艺','滑块','718H',16.50,'170x78x55','P-DWG-UT-R-02','A','HRC50','抛光','2026-04-02 10:10:00','2026-04-02 10:10:00',170.00,78.00,55.00,1,0,'pending',0,920104,920104,'M-UT-202604-02');

INSERT INTO part (id,part_no,part_name,mold_id,process_id,process_name,category,material,weight,dimension,drawing_no,drawing_version,hardness,surface_treatment,created_at,updated_at,length,width,height,quantity,completed_quantity,status,is_deleted,created_by,updated_by,mold_no) VALUES
(921105,'M260040.P3-凹模-053','凹模',921003,'920603','M260040.P3-凹模-053工艺','成型件','718H',18.00,'144x81x30','P-DWG-M260040-P3-01','A','HRC56',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',144.00,81.00,30.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921106,'M260040.P3-成型块-042','成型块',921003,'920604','M260040.P3-成型块-042工艺','成型件','718H',22.00,'107x62x75','P-DWG-M260040-P3-02','A','HRC51',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',107.00,62.00,75.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921107,'M260040.P3-冲头-031','冲头',921003,'920605','M260040.P3-冲头-031工艺','成型件','718H',19.00,'105x101x24','P-DWG-M260040-P3-03','A','HRC60',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',105.00,101.00,24.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921108,'M260040.P3-嵌件-016','嵌件',921003,'920606','M260040.P3-嵌件-016工艺','镶件','718H',8.00,'27x31x45','P-DWG-M260040-P3-04','A','HRC57',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',27.00,31.00,45.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921109,'M260040.P3-凸模-055','凸模',921003,'920607','M260040.P3-凸模-055工艺','成型件','718H',17.00,'81x123x51','P-DWG-M260040-P3-05','A','HRC55',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',81.00,123.00,51.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921110,'M260040.P3-脱料板-068','脱料板',921003,'920608','M260040.P3-脱料板-068工艺','模板','718H',48.00,'369x287x139','P-DWG-M260040-P3-06','A','HRC44',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',369.00,287.00,139.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921111,'M260040.P3-斜导柱-056','斜导柱',921003,'920609','M260040.P3-斜导柱-056工艺','滑动件','718H',15.00,'124x93x56','P-DWG-M260040-P3-07','A','HRC51',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',124.00,93.00,56.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921112,'M260040.P3-斜楔-027','斜楔',921003,'920610','M260040.P3-斜楔-027工艺','滑动件','718H',14.00,'113x100x72','P-DWG-M260040-P3-08','A','HRC49',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',113.00,100.00,72.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921113,'M260040.P3-斜楔-038','斜楔',921003,'920611','M260040.P3-斜楔-038工艺','滑动件','718H',14.50,'122x106x32','P-DWG-M260040-P3-09','A','HRC51',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',122.00,106.00,32.00,1,0,'pending',0,920104,920104,'M260040.P3'),
(921114,'M260040.P3-型腔-005','型腔',921003,'920612','M260040.P3-型腔-005工艺','成型件','718H',16.00,'187x122x41','P-DWG-M260040-P3-10','A','HRC55',NULL,'2026-04-02 10:15:00','2026-04-02 10:15:00',187.00,122.00,41.00,1,0,'pending',0,920104,920104,'M260040.P3');

INSERT INTO bom (id,bom_no,mold_id,part_id,material_id,material_name,specification,quantity,unit,stock_quantity,shortage_quantity,is_purchased,purchase_id,expected_date,remark,created_at,updated_at,is_deleted,created_by,updated_by,allocated_quantity) VALUES
(921201,'BOM-UT-202604-001',921001,921101,920401,'718H钢材','300x400x80',50.000,'KG',120.000,0.000,0,NULL,NULL,'左门板前模仁钢材','2026-04-02 10:15:00','2026-04-02 10:15:00',0,920104,920104,0),
(921202,'BOM-UT-202604-002',921001,921101,920402,'导柱D20','D20x150',4.000,'PCS',2.000,2.000,0,NULL,NULL,'左门板前模仁导柱缺2支','2026-04-02 10:15:00','2026-04-02 10:15:00',0,920104,920104,0),
(921203,'BOM-UT-202604-003',921001,921102,920403,'内六角螺丝M8','M8x20',20.000,'PCS',500.000,0.000,0,NULL,NULL,'左门板动模仁紧固件','2026-04-02 10:15:00','2026-04-02 10:15:00',0,920104,920104,0),
(921204,'BOM-UT-202604-004',921001,921102,920404,'纯铜电极料','Cu-Block',5.000,'KG',3.000,2.000,0,NULL,NULL,'左门板动模仁电极料缺2KG','2026-04-02 10:15:00','2026-04-02 10:15:00',0,920104,920104,0),
(921205,'BOM-UT-202604-005',921002,921103,920401,'718H钢材','300x400x80',30.000,'KG',120.000,0.000,0,NULL,NULL,'右门板滑块A钢材齐套','2026-04-02 10:15:00','2026-04-02 10:15:00',0,920104,920104,0),
(921206,'BOM-UT-202604-006',921002,921104,920403,'内六角螺丝M8','M8x20',30.000,'PCS',500.000,0.000,0,NULL,NULL,'右门板滑块B紧固件齐套','2026-04-02 10:15:00','2026-04-02 10:15:00',0,920104,920104,0);

INSERT INTO bom (id,bom_no,mold_id,part_id,material_id,material_name,specification,quantity,unit,stock_quantity,shortage_quantity,is_purchased,purchase_id,expected_date,remark,created_at,updated_at,is_deleted,created_by,updated_by,allocated_quantity) VALUES
(921207,'BOM-M260040-P3-001',921003,921105,920405,'718H预硬钢','300x200x80',8.000,'KG',12.000,0.000,0,NULL,NULL,'凹模主料，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921208,'BOM-M260040-P3-002',921003,921106,920405,'718H预硬钢','300x200x80',7.000,'KG',10.000,0.000,0,NULL,NULL,'成型块主料，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921209,'BOM-M260040-P3-003',921003,921107,920406,'电极铜料','Cu-Block',3.000,'KG',2.000,1.000,0,NULL,NULL,'冲头电极铜料，缺1KG','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921210,'BOM-M260040-P3-004',921003,921108,920405,'718H预硬钢','300x200x80',4.000,'KG',6.000,0.000,0,NULL,NULL,'嵌件主料，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921211,'BOM-M260040-P3-005',921003,921109,920407,'SKD11模块料','200x120x60',5.000,'KG',4.000,1.000,0,NULL,NULL,'凸模耐磨料，缺1KG','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921212,'BOM-M260040-P3-006',921003,921110,920405,'718H预硬钢','300x200x80',20.000,'KG',25.000,0.000,0,NULL,NULL,'脱料板主料，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921213,'BOM-M260040-P3-007',921003,921111,920408,'内六角螺丝M8','M8x20',12.000,'PCS',40.000,0.000,0,NULL,NULL,'斜导柱装配紧固件，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921214,'BOM-M260040-P3-008',921003,921112,920407,'SKD11模块料','200x120x60',4.000,'KG',6.000,0.000,0,NULL,NULL,'斜楔027主料，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921215,'BOM-M260040-P3-009',921003,921113,920407,'SKD11模块料','200x120x60',5.000,'KG',5.000,0.000,0,NULL,NULL,'斜楔038主料，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0),
(921216,'BOM-M260040-P3-010',921003,921114,920406,'电极铜料','Cu-Block',2.000,'KG',3.000,0.000,0,NULL,NULL,'型腔电极铜料，无缺料','2026-04-02 10:18:00','2026-04-02 10:18:00',0,920104,920104,0);

SELECT setval('sys_dept_dept_id_seq', GREATEST(COALESCE((SELECT MAX(dept_id) FROM sys_dept), 1), 1), true);
SELECT setval('sys_user_user_id_seq', GREATEST(COALESCE((SELECT MAX(user_id) FROM sys_user), 1), 1), true);
SELECT setval('partner_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM partner), 1), 1), true);
SELECT setval('warehouse_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM warehouse), 1), 1), true);
SELECT setval('material_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM material), 1), 1), true);
SELECT setval('material_batch_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM material_batch), 1), 1), true);
SELECT setval('operation_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM operation), 1), 1), true);
SELECT setval('process_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM process), 1), 1), true);
SELECT setval('process_operation_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM process_operation), 1), 1), true);
SELECT setval('equipment_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM equipment), 1), 1), true);
SELECT setval('equipment_operation_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM equipment_operation), 1), 1), true);
SELECT setval('contract_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM contract), 1), 1), true);
SELECT setval('project_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM project), 1), 1), true);
SELECT setval('project_node_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM project_node), 1), 1), true);
SELECT setval('mold_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM mold), 1), 1), true);
SELECT setval('part_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM part), 1), 1), true);
SELECT setval('bom_id_seq', GREATEST(COALESCE((SELECT MAX(id) FROM bom), 1), 1), true);

COMMIT;
