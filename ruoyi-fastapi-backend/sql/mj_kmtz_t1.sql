/*
 Navicat Premium Data Transfer

 Source Server         : 192.168.2.2
 Source Server Type    : SQL Server
 Source Server Version : 11003000 (11.00.3000)
 Source Host           : 192.168.2.2:1433
 Source Catalog        : BPMDATA
 Source Schema         : dbo

 Target Server Type    : SQL Server
 Target Server Version : 11003000 (11.00.3000)
 File Encoding         : 65001

 Date: 07/04/2026 14:14:35
*/


-- ----------------------------
-- Table structure for mj_kmtz_t1
-- ----------------------------
IF EXISTS (SELECT * FROM sys.all_objects WHERE object_id = OBJECT_ID(N'[dbo].[mj_kmtz_t1]') AND type IN ('U'))
	DROP TABLE [dbo].[mj_kmtz_t1]
GO

CREATE TABLE [dbo].[mj_kmtz_t1] (
  [taskid] int  NOT NULL,
  [itemid] int  IDENTITY(1,1) NOT NULL,
  [sb_tupian] nvarchar(max) COLLATE Chinese_PRC_CI_AS  NULL,
  [sb_nr] nvarchar(max) COLLATE Chinese_PRC_CI_AS  NULL,
  [jx] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [wl_no] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [wl_ms] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [prd_name] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [kc_num] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [kc_clfs] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [zb_no] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [mj_no] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [gc_lx] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [qz] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [jiaoqi] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [yj_sl] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [lcc] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [amt_1] numeric(18,4)  NULL,
  [amt_2] numeric(18,4)  NULL,
  [amt_3] numeric(18,4)  NULL,
  [beizhu] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL
)
GO

ALTER TABLE [dbo].[mj_kmtz_t1] SET (LOCK_ESCALATION = TABLE)
GO


-- ----------------------------
-- Records of mj_kmtz_t1
-- ----------------------------
SET IDENTITY_INSERT [dbo].[mj_kmtz_t1] ON
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'52376', N'1', N'202012140035', N'1处大凸包取消
2处压平边增加', N'65A81FEVS ', N'1250368 ', N'金属支架\RSAG8.038.8367\中性', N'电源板固定支架', NULL, NULL, NULL, N'M200033', N'工程模', NULL, N'20/12/29', N'根据客户要求提供', N'瑞利杰', N'2.3000', N'2.1900', N'0.1100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'52611', N'2', N'202012160007', N'4处冲孔 位置及直径修改，3处切边位置修改；1处压毛边修改', N'75U9G-PRO', N' 1251309  ', N'金属支架\RSAG8.038.8403\中性\ROH', N'金属支架', NULL, NULL, NULL, N'M200036', N'工程模', NULL, N'20/12/25', N'根据客户要求提供', N'瑞利杰', N'1.0900', N'0.8100', N'0.2800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'54960', N'3', N'202012190001', N'模具改模，增加贴胶工艺', N'85U7G', N'1250022', N'钣金支架RSAG8.038.8336', N'钣金支架', NULL, NULL, NULL, N'M200027', N'工程模', NULL, N'20/12/26', N'根据客户要求提供', N'瑞利杰', N'1.8600', N'1.3000', N'0.5600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'58393', N'4', N'202101030033', N'1、缺口形态有调整
2铆柱降低1mm', N'TJ55M650', N'1249912', N'RSAG8.038.8311', N'底座转接', NULL, NULL, NULL, N'M200034', N'工程模', NULL, N'21/01/10', N'根据客户要求提供', N'瑞利杰', N'1.2000', N'1.0950', N'0.1050', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'62661', N'5', N'202101280011', N'P3增加一处冲孔', N'LOEWE-55A81FEVS', N'1250199', N'底座连接支架\RSAG8.038.8349\ROH', N'底座连接支架', NULL, NULL, NULL, N'M200047', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'利浩', N'0.6000', N'0.3500', N'0.2500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'62661', N'6', N'202101280012', N'P4冲孔 --2处冲孔修改', N'LOEWE-55A81FEVS', N'1250202', N'金属支架\RSAG8.038.8351\中性\ROH', N'soundbar支架', NULL, NULL, NULL, N'M200051', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'利浩', N'0.3600', N'0.2000', N'0.1600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'62661', N'7', N'202101280020', N'P2冲孔+刻印----2处冲孔修改', N'LOEWE-55A81FEVS', N'1250286', N'端子板\RSAG8.041.1871\黑\侧\ROH', N'左端子板', NULL, NULL, NULL, N'M200055', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'利浩', N'0.3600', N'0.2000', N'0.1600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'62661', N'8', N'202101280021', N'P1复合下料-----2处冲孔修改', N'LOEWE-55A81FEVS', N'1250298', N'RSAG8.041.1871', N'右端子板', NULL, NULL, NULL, N'M200056', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'利浩', N'0.4500', N'0.2000', N'0.2500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'62661', N'9', N'202101280014', N'P1拉伸成型--2处增加压筋
P2 切边+刻印+冲孔--2处加避位
P3切边+翻孔--2处加避位', N'LOEWE-55A81FEVS', N'1250374', N'金属支架\RSAG8.038.8368\黑\ROH', N'上横梁', NULL, NULL, NULL, N'M200054', N'工程模', NULL, N'D+8', N'根据客户要求提供', N'利浩', N'0.9000', N'0.5000', N'0.4000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'62661', N'10', N'202101280015', N'P1 成形 冲孔--3处凸包修改
P2 复合下料-- 3处切边仿型
P3 折弯+抽芽+刻印--3处刻印增加，凸包避位增加', N'LOEWE-55A81FEVS', N'1250201', N'金属支架\RSAG8.038.8350\中性\ROH', N'硬盘支架', NULL, NULL, NULL, N'M200052', N'工程模', NULL, N'D+12', N'根据客户要求提供', N'利浩', N'1.4500', N'1.0000', N'0.4500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'62661', N'11', N'202101280016', N'P1 凸包 --取消中间凸包，新做压料板
P2复合下料--4处切边仿型镶件
P3抽芽+刻印+打断差+翻边--凸包整形修改', N'LOEWE-55A81FEVS', N'1250209', N'金属支架\RSAG8.038.8354\中性\ROH', N'电源固定支架', NULL, NULL, NULL, N'M200048', N'工程模', NULL, N'D+12', N'根据客户要求提供', N'利浩', N'1.7500', N'1.2500', N'0.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'70105', N'12', N'202103220039', N'1、孔形象变更
2、缺口取消', N'安装板 右安装板 左', N'21622212162220', N'L04111641L04111640', N'安装板 右安装板 左', NULL, NULL, NULL, N'M200022', N'工程模', NULL, N'21/03/28', N'根据客户要求提供', N'待定', N'1.3500', N'0.9600', N'0.3900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'70823', N'13', N'202103260003', N'两角冲切加大10mm（模具为龙门冲切模具', N'后背板', N'2078575', N'后背板下部切角冲切子模', N'后背板下部切角冲切子模', NULL, NULL, NULL, N'20-02-24', N'连续模', NULL, N'21/3/25', N'根据客户要求提供', N'客户', N'0.5000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'70823', N'14', N'202103260004', N'两个方孔冲切箭头方向移动115mm（具体以图纸为准）要求下模镶块，上模快换。', N'后背板', N'2078575', N'后背板下部切角冲切子模', N'后背板下部切角冲切子模', NULL, NULL, NULL, N'20-02-25', N'连续模', NULL, N'21/03/25', N'根据客户要求提供', N'客户', N'0.5000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'70825', N'15', N'202103260005', N'中间方形凹槽取消
增加冲压警示汉字，要求汉字冲压做成快换结构，即可快速切换成有汉字和没有汉字的状态', N'秦岭项目', N'1947495', N'控制板盒盖', N'秦岭项目', NULL, NULL, NULL, N'18-09-06', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'客户', N'0.9000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'72514', N'16', N'202104020055', N'新增交流开关孔', N'65MR6B', N'设变后刻印号物料号变更', N'RSAG8.041.1883', N'端子板', NULL, NULL, NULL, N'M210019', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.3000', N'0.3000', N'0.0000', N'待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'72514', N'17', N'202104020056', N'通孔改为沉孔', N'CP200-65', N'1233093', N'RSAG8.038.7675', N'小铝支架', NULL, NULL, NULL, N'19-12-02', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.6700', N'0.6700', N'0.0000', N'待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'73024', N'18', N'202104080064', N'1.增加图示缺口；
2.增加图中两个M3翻边攻丝孔
', N'75L9', N'1246035 ', N'1246035 ', N'金属支架', NULL, NULL, NULL, N'19-07-08', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.4200', N'1.4200', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'80589', N'19', N'202105250026', N'线位置增加 mark线', N'86MR7A', N' 282613', N'后壳\RSAG8.034', N'大后壳', NULL, NULL, NULL, N'M200021', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.5600', N'0.4900', N'0.0700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'81953', N'20', N'202106020053', N'焊接铁片厚度1.2mm', N'65A81FEVS ', N'1250365 1250366', N'金属支架\RSAG8.038.8364\中性\ROH', N'右扬声器支架', NULL, NULL, NULL, N'M200030', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'瑞利杰', N'1.5450', N'1.3221', N'0.2229', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'81953', N'21', N'202106020056', N'1处切边缩短6`8；2处压毛边修改', N'东芝DBR-4T210', N'1240401', N'金属支架\RSAG8.038.7955\中性\ROH', N'金属支架', NULL, NULL, NULL, N'''20-04-18', N'工程模', NULL, N'D+16', N'根据客户要求提供', N'瑞利杰', N'2.0000', N'1.8532', N'0.1468', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'82107', N'22', N'202106030043', N'1、Emboss (4ea)
2、M3 Screw Burring hole
3、Emboss (4ea)
4、Change Tool mark "B"', N'JC61-06209A', N'JC61-06209A', N'BRACKET-BASE DCF', N'JC61-06209A', NULL, NULL, NULL, N'M200071', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'新兴', N'0.0000', NULL, NULL, N'“0“代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'83701', N'23', N'202106050012', N'增加凸台4处', N'压缩机支撑板', N'1996014', N'LX-00032988-001', N'L04090374', NULL, NULL, NULL, N'移管模具', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'客户', N'2.3000', N'1.5481', N'0.7519', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'83905', N'24', N'202106150064', N'在现有检具上两侧每隔100MM增加一处定位销', N'检具', N'加工定位销孔', N'需要加工大约30个定位销孔', N'检具', NULL, NULL, NULL, N'检具', N'加工定位销孔', NULL, N'21/6/16', N'根据客户要求提供', N'客户', N'0.4500', N'0.2000', N'0.2500', N'报价0.45万')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'86262', N'25', N'202106290004', N'修改尺寸25->27', N' JC61-08310A', N' JC61-08310A', N' JC61-08310A', N' JC61-08310A', NULL, NULL, NULL, N'M200006', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'亿和', N'0.0000', N'0.0000', N'0.0000', N'免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'86345', N'26', N'202106180026', N' 1243255 派生品 变更端子开孔', N'43BM66A', N'1266084', N'端子板\RSAG8.041.1886\黑\侧\ROH', N'端子板', NULL, NULL, NULL, N'20-06-03', N'连续模', NULL, N'D+5', N'根据客户要求提供', N'瑞利杰', N'0.6612', N'0.6612', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'86345', N'27', N'202106290040', N'1253911派生品
5处冲孔大小位置修改，1处刻印修改', N'86WR6BE', N'1266070 ', N'RSAG8.041.1875-02  ', N'端子板', NULL, NULL, NULL, N'M200111', N'连续模', NULL, N'D+5', N'据客户要求提供', N'瑞利杰', N'1.2600', N'1.1832', N'0.0700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'86345', N'28', N'202106290041', N'1261775派生品
5处冲孔大小位置修改，1处刻印修改', N'65WR6BE', N'1266128', N'RSAG8.041.1876-02', N'端子板', NULL, NULL, NULL, N'M210019', N'连续模', NULL, N'D+5', N'据客户要求提供', N'瑞利杰', N'1.7000', N'1.5142', N'0.1800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'87036', N'29', N'202107010045', N'删除3个侧端子开孔 原物料号1254805设变后物料号1265699', N'65&75MR6B', N'1265699', N'端子板\RSAG8.041.1885\黑\侧\ROH', N'端子板', NULL, NULL, NULL, N'M210019', N'连续模', NULL, N'D+1', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'免费，拔掉冲头即可')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'87036', N'30', N'202107020051', N'增加电源开关开孔。', N'65&75MR6B', N'1265699', N'端子板\RSAG8.041.1885\黑\侧\ROH', N'端子板', NULL, NULL, NULL, N'M210019', N'连续模', NULL, N'D+5', N'根据客户要求提供', N'瑞利杰', N'0.2800', N'0.2800', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88748', N'31', N'202107120030', N'1、形状变更
2、刻印变更', N'Gemstone 2.0', N'6ER04-00013', N'BRACKET-BASE KB', N'6ER04-00013', NULL, NULL, NULL, N'''19-08-11', N'连续模', NULL, N'待定', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'32', N'202107120058', N'切边 冲孔压毛边折弯--共计13处全部移位修改; 新做零件21件，修改17块板
 ', N'RDN21164', N'RDN21164', N'BKT:MAIN FAN', N'BKT:MAIN FAN', NULL, NULL, NULL, N'M210059', N'工程模', NULL, N'D+12', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.4152', N'0.0000', N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'33', N'202107120060', N'上图洋红色线为增加设变位置；共计修改7处；
 修改模板14块；新制零件28件', N'RDN21301', N'RDN21301 B → C EC(1)', N'BKT:FAN:PSU', N'BKT:FAN:PSU', NULL, NULL, NULL, N'M210060', N'工程模', NULL, N'D+12', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.1200', N'0.0000', N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'34', N'202107120061', N'修改位置7处；
 修改模板7块，新制零件18件', N'RDN23225', N'RDN23225', N'BKT_WINDOW HOLDER_DOOR', N'RDN23225', NULL, NULL, NULL, N'M210076', N'连续模', NULL, N'D+12', N'据客户要求提供', N'瑞利杰', N'0.0000', N'0.7000', N'0.0000', N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'35', N'202107120062', N'P1 P2 模具模板零件无法使用；邀请确认新开冲孔切边模具；
P3 P4 工序增加及修改 折弯17处；', N'RDN21114', N'RDN21114 B → C EC(1)', N'FRAME:REAR:LOWER', N'FRAME:REAR:LOWER', NULL, NULL, NULL, N'M210057', N'连续模', NULL, N'D+12', N'据客户要求提供', N'瑞利杰', N'0.0000', N'22.1000', N'0.0000', N'0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'36', N'202107120066', N'4处冲孔增加，修改模板6块，新制零件8件', N'RDN21162', N'RDN21162 A → B EC(2)', N'FRAME:SUPPORT:TOP', N'FRAME:SUPPORT:TOP', NULL, NULL, NULL, N'M210058', N'工程模', NULL, N'D+12', N'据客户要求提供', N'瑞利杰', N'0.0000', N'0.5000', N'0.0000', N'0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'37', N'202107120067', N'绿色位置为本次设变修改内容，共计14处+9处抽芽避位
预计修改模板：8块；新制零件28件', N'RDN21805', N'RDN21805 A → B EC(1)', N'CLIP BELLOWS', N'CLIP BELLOWS', NULL, NULL, NULL, N'M210061', N'工程模', NULL, N'D+12', N'据客户要求提供', N'瑞利杰', N'0.0000', N'0.8900', N'0.0000', N'0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'38', N'202107130063', N'改变基准孔直径和公差', N'RDN22013 ', N'RDN22013->RDN22013A', N'BKT X MOTOR MP2', N'BKT X MOTOR MP2', NULL, NULL, NULL, N'M210064', N'连续模', NULL, N'D+12', N'据客户要求提供', N'瑞利杰', N'0.0000', N'0.1000', N'0.0000', N'0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'88914', N'39', N'202107130062', N'CLINCHING BOLT 변경
长度由17mm→  25mm', N'RDN22056', N'RDN22061->RDN22061A', N'BKT TENSION Y DRIVE BELT', N'BKT TENSION Y DRIVE BELT', NULL, NULL, NULL, N'M210067', N'工程模', NULL, N'D+12', N'据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'91741', N'40', N'202107290005', N'1处切边修改，1处凸台增加，6处避位增加  修改模板7块，新做零件6件', N'RDN23113', N'RDN23113', N'BKT 2 OP', N'RDN23113', NULL, NULL, NULL, N'M210078', N'工程模', NULL, N'D+18', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.4294', N'0.0000', N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'96191', N'41', N'202108140008', N'尺寸变更
Shift 1.5mm→1mm
', N'RDN23233', N'RDN23233', N'BKT_HINGE_LOWER_DOOR', N'RDN23233', NULL, NULL, NULL, N'M210077', N'连续模', NULL, N'21/08/23', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.6893', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'96492', N'42', N'202108160017', N'4处切边修改，加料30.0', N'LX-00034093-001', N'2150064', N'B04011090', N'U壳改模', NULL, NULL, NULL, N'移管模具', N'工程模', NULL, N'21/08/31', N'根据客户要求提供', N'客户', N'3.4800', N'1.7420', N'1.7380', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'97895', N'43', N'202108240019', N'P1工程新制
P2/P3/P4设变', N'80L9F', N'303427-0120', N'RSAG6.150.1538 ', N'支架组件', NULL, NULL, NULL, N'20-06-09A', N'工程模', NULL, N'21/09/12', N'根据客户要求提供', N'瑞利杰', N'4.5000', N'3.2000', N'1.3000', N'在277090-0120支架组件 RSAG6.1501504 上派生 ')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'98011', N'44', N'202108240073', N'1、M3 TAP HOLE 10EA 추가
검정 분체도장 추가
2、CUT 형상 추가
3、지시부 HAMMING 삭제 
및
홀 거리 변경
8mm → 12mm
', N'RDN22101', N'RDN22101', N'BED_FRAME', N'BED_FRAME', NULL, NULL, NULL, N'M210055', N'工程模', NULL, N'21/07/30', N'根据客户要求提供', N'瑞利杰', N'2.0000', N'1.2800', N'0.7200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'98011', N'45', N'202108240074', N'1、center 3mm 이동
홀5개소
2、HOLE 5개소 위치 이동 (3mm)
3、CLAMP 장착 HOLE 추가
', N'RDN22092', N'RDN22092', N'Z_MOTOR_BKT', N'Z_MOTOR_BKT', NULL, NULL, NULL, N'M210054', N'工程模', NULL, N'21/07/30', N'根据客户要求提供', N'瑞利杰', N'1.2000', N'0.8600', N'0.3400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'98528', N'46', N'202108270011', N'翻孔向右侧移动40mm
翻边孔向右侧移动1mm
取消避让孔', N'49BM66AE(A000)', N'1269947', N'端子板\RSAG8.041.1895\黑\侧\ROH', N'端子板', NULL, NULL, NULL, N'20-06-03', N'连续模', NULL, N'21/09/5', N'8个', N'瑞利杰', N'0.2800', N'0.2800', N'0.0000', N'派生品
原物料号1266084')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'99332', N'47', N'202108310063', N'CUT 10.00mm
CUT  5mm
1处切边修改，1处压毛边调整，3处内定位位置修改 ，2套模具 新作零件10件，修改模板13块
 ', N'RDN23143', N'RDN23143', N'BKT SIDE COVER', N'RDN23143', NULL, NULL, NULL, N'M210079', N'工程模', NULL, N'21/09/06', N'10', N'瑞利杰', N'0.0000', N'0.7119', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'100585', N'48', N'202109020021', N'切边修改，2处折弯修改', N'518改模', N'2097886', N'LX-00034642-001', N'底部右墙板', NULL, NULL, NULL, N'LX-00034642-001', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'客户', N'4.9000', N'2.9380', N'1.9620', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'100585', N'49', N'202109020022', N'2处切边修改，2处折弯调整', N'518改模', N'2097888', N'LX-00034642-002', N'底部加强铁部件', NULL, NULL, NULL, N'LX-00034642-002', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'客户', N'6.0000', N'2.9606', N'3.0394', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'100585', N'50', N'202109020023', N'处切边修改，1处冲孔修改，1处增加凸包', N'518改模', N'2157977', N'LX-00034642-003', N'下前梁加强铁', NULL, NULL, NULL, N'LX-00034642-003', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'客户', N'1.0000', N'2.1922', N'-1.1922', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'100927', N'51', N'202109080013', N'蓝色箭头所指的凸包距离切边太近，成型时无法设计压料块，邀请检讨将补强凸包由2.8降低到1.8', N'6QN35-00025', N'6QN35-00025 -1-2-', N'6QN35-00025', N'6QN35-00025', NULL, NULL, NULL, N'M210047', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.2317', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'106844', N'52', N'202110140054', N'1、新增加压包，改后产品要保障产品平面度，平面度0.5
2、切口形状更改', N'H7B02185F', N'H7B02185F', N'风扇支撑板', N'H7B02185F', NULL, NULL, NULL, N'移管模具', N'工程模', NULL, N'21/10/20', N'根据客户要求提供', N'瑞利杰', N'3.7500', N'2.7300', N'1.0300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'106852', N'53', N'202110140062', N'A 尺寸变更为 6.35', N'JC61-04032A', N'JC61-04032A', N'JC61-04032A', N'JC61-04032A', NULL, NULL, NULL, N'19-10-30', N'连续模', NULL, N'2021/10/20', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'"0"代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'107287', N'54', N'202110150058', N'1处U槽取消，1处凸包翻孔增加', N'310门外壳', N'JC14024', N'JC14024', N'JC14024', NULL, NULL, NULL, N'移管模具', N'工程模', NULL, N'2021/10/20', N'根据客户要求提供', N'客户', N'3.8081', N'2.0000', N'1.8000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'107837', N'55', N'202110200020', N'白色线最新，缺口加大；P1 修改模板零件8件，新作2件', N'65MR7A侧端子板', N'1238955', N' 端子板 RSAG8_041_1858', N'端子板 ', NULL, NULL, NULL, N'20-03-18', N'连续模', NULL, N'2021/10/25', N'根据客户要求提供', N'瑞利杰', N'0.4600', N'0.3500', N'0.1100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'107837', N'56', N'202110200021', N'红色线最新，缺口加大；P1 修改模板零件8件，新作6件', N'86MR7A', N'1248074 ', N'RSAG8.041.1867', N'侧端子板', NULL, NULL, NULL, N'M200016', N'工程模', NULL, N'2021/10/25', N'根据客户要求提供', N'瑞利杰', N'0.5400', N'0.4100', N'0.1300', N'1264368一起变不影响')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'107837', N'57', N'202110200022', N' P1 上冲孔取消', N'86MR7A', N' 282613', N'后壳\RSAG8.034', N'大后壳', NULL, NULL, NULL, N'M200021', N'工程模', NULL, N'2021/10/25', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'拔掉冲头，不产生费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'108111', N'58', N'202110210016', N'增加M3抽芽孔
按照新图纸进行', N'43BM66A', N'1266084', N'端子板\RSAG8.041.1886\黑\侧\ROH', N'端子板', NULL, NULL, NULL, N'20-06-03', N'连续模', NULL, N'D+1', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'“0”代表免费2021年8月27号已设变 设变提案编号
KMTZ202108270001')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'109608', N'59', N'202110290014', N'1. 改变形状。
2. 增加孔', N'6ER04-00013', N'6ER04-00013', N'6ER04-00013', N'6ER04-00013', NULL, NULL, NULL, N'19-08-11', N'连续模', NULL, N'2021/11/12', N'500', N'瑞利杰', N'0.0000', N'1.6900', N'0.0000', N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'109716', N'60', N'202110290051', N'限位块此这边高度增加2mm', N'700钣金11组', N'11-117-B09022855-001+002-R1+R2MXWK-0320', N'21955892195594', N'门钣金止挡', NULL, NULL, NULL, N'M210031', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'0.4900', N'0.4520', N'0.0380', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'110241', N'61', N'202111010100', N'增加抽芽孔8-- 直径3.2的孔', N'干衣机', N'2174433', N'后背板', N'2174433', NULL, NULL, NULL, N'M200063', N'工程模', NULL, N'2021/11/10', N'根据客户要求提供', N'客户', N'2.3000', N'1.5594', N'0.7406', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'110528', N'62', N'202111030003', N'左右件6处增加抽芽；预计新作零件75件;修改模板20块', N'58L ', N'1973055  1973057 ', N'加强件', N'加强件', NULL, NULL, NULL, N'18-03-39', N'连续模', NULL, N'2021/11/10', N'根据客户要求提供', N'瑞利杰', N'4.5184', N'3.4239', N'1.0761', N'1973055  1973057共模')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'110528', N'63', N'202111030005', N'左右件4处增加抽芽；预计新作零件44件;修改模板15块；', N'68L  ', N'1913206  1913135 ', N'加强件支架', N'加强件支架', NULL, NULL, NULL, N'16-01-03', N'工程模', NULL, N'2021/11/10', N'根据客户要求提供', N'瑞利杰', N'3.7816', N'2.3052', N'1.4764', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'110536', N'64', N'202111030034', N'2处抽芽取消，1处抽芽增加 ;P2 修改模板7块；新作零件4件；P3 P4 P5增加抽芽避位', N'干衣机', N'2190155', N'辅热壳体', N'LX-00031152-003', NULL, NULL, NULL, N'M210027', N'工程模', NULL, N'2021/11/07', N'根据客户要求提供', N'客户', N'0.5200', N'0.5142', N'0.0058', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'110536', N'65', N'202111030035', N'1处切边修改;P1 修改模板3块；新作零件3件', N'干衣机', N'2190154', N'辅热保护罩', N'LX-00031152-004', NULL, NULL, NULL, N'M210028', N'工程模', NULL, N'2021/11/07', N'根据客户要求提供', N'客户', N'0.2800', N'0.2712', N'0.0088', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'111082', N'66', N'202111060023', N'1. Change shape.
2. Change hole size and change shape
3. Revision changed
', N'6ER04-00012', N'6ER04-00012', N'BRACKET-HOLDER HINGE', N'6ER04-00012', NULL, NULL, NULL, N'19-08-10', N'连续模', NULL, N'2021/11/12', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'2.4182', N'0.0000', N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'111572', N'67', N'202111090016', N'2处缺口位置修改；新作零件6件，修改模板6块', N'BD-247', N'2228903', N'L04111874LX-00034793-001', N'衬板-钣金新开模', NULL, NULL, NULL, N'M210132', N'连续模', NULL, N'2021/11/09', N'40', N'客户', N'0.4181', N'0.3277', N'0.0904', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'112184', N'68', N'202111110042', N'增加1处冲孔', N'干衣机', N'2021695', N'X04010378', N'加强铁', NULL, NULL, NULL, N'19-03-07', N'工程模', NULL, N'2021/11/21', N'根据客户要求提供', N'瑞利杰', N'0.6000', N'0.4294', N'0.1706', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'113546', N'69', N'202111200021', N'增加刻印2个', N'86WR31A', N'1253911', N'端子板\RSAG8.041.1874\黑\侧\CROH
', N'金属支架', NULL, NULL, NULL, N'M200111', N'工程模', NULL, N'2021/11/29', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0600', N'0.0000', N'“0”代表价格免费
派生03 04 款产品')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'113546', N'70', N'202111200022', N'增加刻印2个', N'65&75MR6B', N'1254805', N'端子板\RSAG8.041.1876\黑\侧\ROH
', N'端子板', NULL, NULL, NULL, N'M210019', N'连续模', NULL, N'2021/11/29', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0600', N'0.0000', N'“0”代表价格免费
派生03 04 款产品')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'114364', N'71', N'202111240034', N'1处冲孔增加，1处冲孔修改，2处冲孔取消；P1B：新作零件7件，修改模板6块', N'RDN21114', N'RDN21114', N'FRAME:REAR:LOWER', N'FRAME:REAR:LOWER', NULL, NULL, NULL, N'M210057', N'连续模', NULL, N'D+15', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.3400', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'114364', N'72', N'202111240035', N'3处冲孔增加，2处切边修改 ；P1 ：新作零件8件，修改模板8块', N'RDN21162', N'RDN21162', N'FRAME:SUPPORT:TOP', N'FRAME:SUPPORT:TOP', NULL, NULL, NULL, N'M210058', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.5200', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'114364', N'73', N'202111240036', N'2处抽芽为M3芽孔 ；P1 ：新作零件2件 ', N'RDN21301', N'RDN21301', N'BKT:FAN:PSU', N'BKT:FAN:PSU', NULL, NULL, NULL, N'M210060', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.1900', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'114770', N'74', N'202111260060', N'1. 1次模具问题点 请整改并完善
 2.平面度模具需要改善，很难保证平面度
  3. 翻边孔冲针经常断，请改善', N'302Z205030', N'302Z205030', N'MOUNT OPERATION', N'302Z205030', NULL, NULL, NULL, N'M200100', N'工程模', NULL, N'2021/12/25', N'根据客户要求提供', N'客户', N'0.0000', N'0.0000', N'0.0000', N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'117347', N'75', N'202112080038', N'公差追加', N'RDN22092', N'RDN22092', N'Z_MOTOR_BKT', N'Z_MOTOR_BKT', NULL, NULL, NULL, N'M210054', N'工程模', NULL, N'2021/12/16', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'117359', N'76', N'202112100007', N'新加两个红框内距离800的壁挂孔
原来那个位置下面各有两个方孔取消掉', N'WZ03', N'263454', N'壁挂支架\RSAG6.162.0247\ROH', N'壁挂支架', NULL, NULL, NULL, N'19-12-09', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.5000', N'0.5000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'118376', N'77', N'202112150061', N'料厚变更2-2.5
产品形象变更', N'65A82FEVS', N'1270696', N'RSAG8.038.8843\ROH
', N'底座连接支架', N'库存116件', N'已按计划送海信', NULL, N'M210133', N'工程模', NULL, N'21/12/25', N'根据客户要求提供', N'瑞利杰', N'6.1000', N'5.2900', N'0.8100', N'产品价格：10.1')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'118393', N'78', N'202112150082', N'2处冲孔移位', N'RDN22101', N'RDN22101', N'BED_FRAME', N'BED_FRAME', N'0', N'0', NULL, N'M210055', N'工程模', NULL, N'D+13', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.3900', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'122507', N'79', N'202201080003', N'1、孔径4.5改为4.0mm
2铆柱直径11改为12mm （详见图片）', N'TJ65M650
6507GJ', N'1249402', N'底座钣金支架
V1/C/121-2066', N'底座钣金支架', N'0', N'海信3个月内消化
如消化不完一次性结算', NULL, N'M200035', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.6450', N'0.6450', N'0.0000', N'"0"代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'123046', N'80', N'202201110014', N'板材厚度由1.2mm调整为1mm', N'550备模
防护罩', N'1576850 ', N'550备模', N'防护罩', N'13700', N'设变前的库存正常消耗。消耗完库存之后自然切换1MM材料生产', NULL, N'20-07-37', N'连续模', NULL, N'变更前消化完', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'"0"代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'125551', N'81', N'202201200019', N'脱料板维修', N'脱料板', N'脱料板', N'脱料板', N'脱料板', N'0', N'0', NULL, N'脱料版', N'0', NULL, N'22/01/22', N'8', N'客户', N'0.4800', N'0.4800', N'0.0000', N'脱料板维修')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'125733', N'82', N'202201210008', N'2处增加压毛边 ；P2 ：新作零件12件，修改模板2块', N'RDN21162', N'RDN21162', N'FRAME:SUPPORT:TOP', N'FRAME:SUPPORT:TOP', N'0', N'库存消化', NULL, N'M210058', N'工程模', NULL, N'22/01', N'根据客户要求提供', N'瑞利杰', N'0.4500', N'0.4500', N'0.0000', N'此设变已修改，补设变通知书')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'129731', N'83', N'202202210042', N'增加冲孔', N'JC61-07747A', N'JC61-07747A', N'JC61-07747A', N'JC61-07747A', N'0', N'0', NULL, N'20-05-13', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'起和', N'0.0000', N'0.3119', N'0.0000', N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'133075', N'84', N'202203030036', N' 红框处新增两个直径为6mm 的圆孔', N'L04060164', N'2110958', N'LX-00037695-004', N'SC-393下前梁改模', N'0', N'0', NULL, N'YGMJ-20220301', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.7500', N'0.7888', N'0.6112', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'133075', N'85', N'202203030037', N'红框处新增两个直径为3.4mm的圆孔', N'L04051424', N'2110965', N'LX-00037695-005', N'SC-393下前梁加强铁改模', N'0', N'0', NULL, N'YGMJ-20220302', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.4500', N'0.7880', N'0.6112', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'134166', N'86', N'202203090015', N'新开一个拉伸模,拉伸凸包平面上有拍平孔，需对其他工序模改模，具体见图纸及改模说明，一个模具衍生过好几个零件号', N'电器盒', N'1969104-D-2106113-D -2124015-C - 2141144,B', N'1969104-D-2106113-D -2124015-C - 2141144,B', N'电器盒', N'0', N'0', NULL, N'移管模具 YGMJ-20220303', N'5', NULL, N'D+25', N'根据客户要求提供', N'客户', N'4.5000', N'4.4000', N'0.1000', N'P1 新制P2-P5改模')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'134383', N'87', N'202203100027', N'产品料厚度1.0mm改为0.55mm', N'BCD-356W
 ', N'2112216', N'B04091341', N'速冷盘', N'0', N'设变前库存消化', NULL, N'20-01-24', N'工程模', NULL, N'2022/03/30', N'根据客户要求提供', N'瑞利杰', N'3.6725', N'3.6725', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'135886', N'88', N'202203210066', N'两处孔位从9mm改到8.5mm', N'48X8400 ', N'1244428             1235063', N'金属支架\RSAG8.038.8820\中性\ROH
金属支架\RSAG8.038.7731\中性\', N'金属支架', N'0', N'设变前库存消化', NULL, N'20-01-31', N'工程模', NULL, N'D+7', N'根据客户', N'瑞利杰', N'0.0000', N'0.0200', N'0.0000', N'1244428
1235063 共模 改模')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'135895', N'89', N'202203210074', N'4处冲孔修改，2处凸包降低 ，4处压毛边修改', N'86WR32A ', N'1274177', N'RSAG8.038.8923\中性\ROH
', N'金属支架', N'140', N'设变前库存消化', NULL, N'M210190', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.3700', N'0.3100', N'0.0600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'135895', N'90', N'202203210075', N'4处冲孔修改，2处凸包降低 ，4处压毛边修改', N'86WR32A ', N'1274178', N'RSAG8.038.8924\中性\ROH
', N'金属支架', N'160', N'设变前库存消化', NULL, N'M210191', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.3700', N'0.3100', N'0.0600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'136020', N'91', N'202203220018', N'1、Delete 3EA of clamp assembly holes
2、Add 2EA of clamp assembly holes(Φ4.8±0.1)
详见右图', N'RDN21114', N'RDN21114', N'FRAME:REAR:LOWER', N'FRAME:REAR:LOWER', N'4', N'设变前库存消化', NULL, N'M210057', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.6400', N'0.0000', N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'136020', N'92', N'202203220019', N'Add clamp assembly hole(Φ4.8)
', N'RDN21301', N'RDN21301', N'BKT:FAN:PSU', N'BKT:FAN:PSU', N'59', N'设变前库存消化', NULL, N'M210060', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.4200', N'0.0000', N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'136178', N'93', N'202203230016', N'1、红框处增加两个直径6mm的孔，冲针可更换', N'SC-510', N'2191597', N'LX-00038042-002
L04060192', N'SC-510在下前梁增加避让孔', N'0', N'0', NULL, N'移管模具YGMJ-20220322-1', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.0000', N'0.8816', N'0.1184', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'136178', N'94', N'202203230017', N'1、红框处增加两个直径2.5mm的孔', N'SC-510', N'2191599', N'LX-00038042-003
L04051604', N'SC-510在下前梁加强铁增加固定孔', N'0', N'0', NULL, N'移管模具YGMJ-20220322-2', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.1000', N'0.7888', N'0.3112', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'136178', N'95', N'202203230018', N'1、红框处增加两个直径5mm的孔，冲针可更改', N'SC-640', N'1830993', N'LX-00038042-005
L04060078', N'SC-640在下前梁加强铁增加固定孔', N'0', N'0', NULL, N'移管模具YGMJ-20220322-3', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.8000', N'0.8816', N'-0.0816', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'136612', N'96', N'202203250028', N'左右件各4处切边修改', N'HZ43E3D', N'1215198 1215199', N'RSAG8.038.7285', N'底座连接支架-左', N'35000', N'设变前库存消化', NULL, N'M200023', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.5660', N'1.2400', N'0.3260', N'1215198
1215199
共模')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'97', N'202204020085', N'模具维修', N'A7AH1380', N'A7AH1380', N'TERMINAL', N'A7AH1380', N'0', N'库存消化', NULL, N'A7AH1380', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.4000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'98', N'202204020084', N'模具维修', N'A7AH4062', N'A7AH4062', N'TERMINAL', N'A7AH4062', N'0', N'库存消化', NULL, N'''14-09-11', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.4000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'99', N'202204020083', N'模具维修', N'A7AH7072', N'A7AH7072', N'CONTACT', N'A7AH7072', N'0', N'库存消化', NULL, N'A7AH7072', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'100', N'202204020082', N'模具维修', N'A7AH1634', N'A7AH1634', N'COVER PLATE LOWER', N'A7AH1634', N'0', N'库存消化', NULL, N'14-09-37', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'4.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'101', N'202204020081', N'模具维修', N'A7AH7071', N'A7AH7071', N'CONTACT', N'A7AH7071', N'0', N'库存消化', NULL, N'A7AH7071', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'102', N'202204020080', N'模具维修', N'A7AH7200', N'A7AH7200', N'FRAME', N'A7AH7200', N'0', N'库存消化', NULL, N'14-09-15', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'6.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'103', N'202204020079', N'模具维修', N'A7AH1376', N'A7AH1376', N'TERMINAL', N'A7AH1376', N'0', N'库存消化', NULL, N'A7AH1376', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'104', N'202204020078', N'模具维修', N'A7AH7005', N'A7AH7005', N'CONTACT', N'A7AH7005', N'0', N'库存消化', NULL, N'A7AH7005', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'105', N'202204020077', N'模具维修', N'IC012611', N'IC012611', N'PLATE:GROUND:ADF HINGE:ICARUS', N'IC012611', N'0', N'库存消化', NULL, N'''16-05-30', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'106', N'202204020076', N'模具维修', N'A7AH1373', N'A7AH1373', N'TERMINAL', N'A7AH1373', N'0', N'库存消化', NULL, N'A7AH1373', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'107', N'202204020075', N'模具维修', N'A7AH1375', N'A7AH1375', N'TERMINAL', N'A7AH1375', N'0', N'库存消化', NULL, N'A7AH1375', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.2000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'108', N'202204020074', N'模具维修', N'A7AH2195', N'A7AH2195', N'GROUND CONTACT', N'A7AH2195', N'0', N'库存消化', NULL, N'A7AH2195', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'109', N'202204020073', N'模具维修', N'A7AH5660', N'A7AH5660', N'REINFORCE PLATE', N'A7AH5660', N'0', N'库存消化', NULL, N'14-10-32', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'2.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'110', N'202204020072', N'模具维修', N'A7AH7087', N'A7AH7087', N'REINFORCE PLATE', N'A7AH7087', N'0', N'库存消化', NULL, N'14-10-30', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'139259', N'111', N'202204020071', N'模具维修', N'A7AH7004', N'A7AH7004', N'CONTACT', N'A7AH7004', N'0', N'库存消化', NULL, N'A7AH7004', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.2000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'140764', N'112', N'202204120007', N'9处切边 冲孔 修改 ;2处压毛边修改，1处刻印修改，2处折弯修改，4处螺柱修改', N'75L9H', N'1275620', N'金属支架
RSAG8.038.9001', N'金属支架', N'4600', N'设变前库存消化', NULL, N'M220002', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'3.3700', N'3.1000', N'0.2700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'142087', N'113', N'202204200007', N'Add M3 tapping on the rear cover assembly hole(7EA)
', N'RDN21114', N'RDN21114', N'FRAME:REAR:LOWER', N'FRAME:REAR:LOWER', N'0', N'设变前库存消化', NULL, N'M210057', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'0.3500', N'0.3900', N'-0.0400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'142536', N'114', N'202204220069', N'18处修改移位，6步避位增加；预计新作零件52；修改模板25块', N'63C82-20002', N'63C82-20002', N'63C82-20002', N'_BRACKET KB BASE C ', N'0', N'设变前库存消化', NULL, N'M220011', N'连续模', NULL, N'22/05/15', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'2.1809', NULL, N'“0“代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'142536', N'115', N'202204220070', N'3处修改 ， 预计新作零件4；修改模板9块', N'63C82-20004', N'63C82-20004', N'63C82-20004', N'BRACKET SUPPORT CP', N'0', N'设变前库存消化', NULL, N'M220012', N'连续模', NULL, N'22/05/15', N'客户要求提供', N'瑞利杰', N'0.0000', N'0.4000', NULL, N'“0“代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'145595', N'116', N'202205100020', N'增加接地抽芽孔和标识', N'北斗项目', N'2021689', N'2021689', N'右侧加强件', N'库存满足后改模', N'库存消化', NULL, N'19-03-04', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.0000', N'0.7458', N'0.2542', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'146083', N'117', N'202205160008', N'1处冲孔修改', N'左、右上铰链部件', N' 1913745', N'LX-00039086-001', N'B01081088', N'0', N'0', NULL, N'16-11-05', N'工程模', NULL, N'2022/05/15', N'根据客户要求提供', N'客户', N'1.0000', N'0.4181', N'0.5819', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'146083', N'118', N'202205160006', N'2处切边修改', N'厅吧166下前梁加强铁', N'2197556', N'LX-00039233-001', N'B04081327', N'0', N'0', NULL, N'移管模具YGMJ-20220516-1', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.1000', N'0.5424', N'0.5576', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'146083', N'119', N'202205160003', N'取消两个螺钉安装孔', N'风冷卧柜190压缩机支撑板', N'1879067(1879065)', N'LX-00039303-001', N'L04090272', N'0', N'0', NULL, N'移管模具YGMJ-20220516-2', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.9000', N'0.9492', N'0.9508', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'146609', N'120', N'202205180069', N'新开 P1B 精冲模具 ', N'BCD-275W', N'1525321', N'LX-00034620-001', N'中铰链部件B01081138', N'0', N'0', NULL, N'M210095', N'工程模', NULL, N'D+20', N'根据客户要求提供', N'客户', N'1.3000', N'1.1000', N'0.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'146751', N'121', N'202205190011', N'增加接地抽芽孔和标识', N'右侧加强件', N'2031429', N'右侧加强件', N'右侧加强件', N'0', N'0', NULL, N'移管模具YGMJ20220520', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.0000', N'0.7910', N'0.2090', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'147119', N'122', N'202205210042', N'增加两个开孔', N'0030102428', N'0030102428', N'0030102428', N'0030102428', N'0', N'0', NULL, N'移管模具YGMJ20220521', N'连续模', NULL, N'2022/06/04', N'根据客户要求提供', N'瑞利杰', N'0.4300', N'0.4300', N'0.0000', N'设变费支付方式: 0180100042F前板161件 按照冲压件开票付款')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'147728', N'123', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'147728', N'124', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'147728', N'125', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'147728', N'126', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'147729', N'127', N'202205250045', N'翻边加到30mm', N'冷柜297', N'2142812', N'L04040362', N'LX-00038144-001', N'0', N'0', NULL, N'20-06-12', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'客户', N'1.7000', N'1.3786', N'0.3214', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'148232', N'128', N'202205280004', N'孔位变更
增加T型转接口', N'70A56FEVS', N'12853651285397 ', N'RSAG8.038.8173-02\L\ROH
RSAG8.038.8174-02\R\ROH ', N'底座连接支架', N'0', N'设变前库存消化', NULL, N'20-08-06', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'2.0919', N'1.7950', N'0.2969', N'1246475  1246477派生品')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'150302', N'129', N'202206050016', N' 模具维修
镶件冲头内导柱磨损严重入块新制', N'A7AH5653', N'A7AH5653', N'PAPER FEED FRAME', N'A7AH5653', N'0', N'库存消化', NULL, N'18-07-08', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'4.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'150302', N'130', N'202206050017', N' 模具维修
脱料板加镶件补平所有内导柱导套弹簧更换', N'A7AH1212', N'A7AH1212', N'RAIL LEFT', N'A7AH1212', N'0', N'库存消化', NULL, N'14-09-04 ', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'3.2000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'150302', N'131', N'202206050018', N' 模具维修
镶件冲头内导柱磨损严重 入块新制', N'A7977721', N'A7977721', N'FRAME / F', N'A7977721', N'0', N'库存消化', NULL, N'A7977721', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'2.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'150302', N'132', N'202206050019', N' 模具维修
镶件冲头内导柱磨损严重入块新制', N'A7977722', N'A7977722', N'FRAME / R', N'A7977722', N'0', N'库存消化', NULL, N'A7977722', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.9000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'150448', N'133', N'202206060003', N'新制一套冲孔入块及冲头', N'JC61-08760A', N'JC61-08760A', N'JC61-08760A', N'JC61-08760A', N'0', N'库存消化', NULL, N'18-12-42', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'0.2900', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'150448', N'134', N'202206060009', N'新制一套冲孔入块及冲头', N'JC61-08742A', N'JC61-08742A', N'JC61-08742A', N'JC61-08742A', N'0', N'库存消化', NULL, N'18-12-38', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'0.3000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'151443', N'135', N'202206100071', N'  螺母柱位置变更
（详见右图））', N'88L9H/100L9H', N'1284842', N'金属支架
RSAG8.038.9265', N'金属支架', N'0', N'设变前产品正常生产', NULL, N'M220002', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.4810', N'1.2850', N'0.1960', N'派生品原物料号1284746')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'152330', N'136', N'202206170049', N'增加冲孔
（详见右图））', N'RDN22026 ', N'RDN22026 ', N'BKT Y HOME MP2', N'BKT Y HOME MP2', N'0', N'设变前库存消化', NULL, N'M210051', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.1500', N'0.1500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'152331', N'137', N'202206170051', N'1处冲孔修改
', N' JC61-08754A ', N' JC61-08754A ', N' JC61-08754A', N' JC61-08754A', N'0', N'消化', NULL, N'18-12-34', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'起和', N'0.0000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'153052', N'138', N'202206220032', N'1）产品形象变更
2）追加孔', N'63C82-20002', N'63C82-20002', N'63C82-20002', N'_BRACKET KB BASE C ', N'0', N'库存消化', NULL, N'M220011', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.1883', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'153235', N'139', N'202206230053', N'1）Punching rib
2)Hole 형상 확대
3)[HPPK R&D]_22.06.21
형상추가
4)Slot
(详见左图）', N'63C82-20004', N'63C82-20004', N'63C82-20004', N'BRACKET SUPPORT CP', N'0', N'设变前库存消化', NULL, N'M220012', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.1611', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'153380', N'140', N'202206240027', N'1.两个定位孔由φ5.0（+0.1，-0.1）改为φ4.7（+0.1,0），只有正公差无负公差
2.下侧两个螺钉孔增加φ7，高0.5mm凸台', N'TJ55M650', N'1249912', N'RSAG8.038.8311', N'底座转接', N'0', N'设变前库存消化', NULL, N'M200034', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.5130', N'0.3860', N'0.1270', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'155872', N'141', N'202207020015', N'左右件切边修改，模具中2处刀口，2处压毛边修改', N'HZ43E3D', N'1215198   1215199', N'RSAG8.038.7285
RSAG8.038.7286', N'底座连接支架-左', N'0', N'设变前库存消化', NULL, N'M200023', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.7200', N'0.5700', N'0.1500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'156581', N'142', N'202207060033', N'内桶轴上2处尺寸影响铆接镶件
下模铆接块新作', N'干衣机', N'2175080', N'法兰盘', N'2175080', N'0', N'0', NULL, N'M200066', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.3503', N'0.1752', N'0.1751', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'163249', N'143', N'202208030015', N'尺寸设变', N'D10334_REV01_TS BRACKET', N'D10334_REV01_TS BRACKET', N'TS  BRACKET
TSR BRACKET', N'TS  BRACKETTSR BRACKET', N'0', N'设变前库存消化', NULL, N'M220004', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'163256', N'144', N'202208030022', N'孔径变更', N'63C82-20002', N'63C82-20002', N'63C82-20002', N'_BRACKET KB BASE C ', N'0', N'设变前库存消化', NULL, N'M220011', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', NULL, N'
“0”代表价格待定
合计
0.0000
0.1611
0.0000
')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'163374', N'145', N'202208030086', N'翻孔增加台阶；预计新作零件8件，修改模板12块；修改模具共2套', N'MINI', NULL, N'波轮盖', N'/', N'0', N'/', NULL, N'18-12-06', N'3序工程模', NULL, N'2022-8-4', N'20', N'客户', N'2.2114', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'167316', N'146', N'202208190039', N'增加定位孔', N'风扇支撑板', N'H7D02185', N'H7D02185', N'H7D02185', N'计划消化', N'计划消化', NULL, N'H7D02185', N'2序', NULL, N'8.31', N'6', N'瑞利杰', N'9000.0000', N'9000.0000', NULL, N'跟客户协商定价')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'167783', N'147', N'202208220075', N'后搭角增加翻孔', N'510/550/580', N'1576857', N'后搭角', N'后搭角', N'50000', N'自然消耗', NULL, N'20-07-35', N'连续模', NULL, N'T+300', N'20', N'瑞利杰', N'1.1704', N'8.7010', N'0.2373', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'169424', N'148', N'202208300099', N'增加开孔，凸包位置调整', N'0180100042G', N'0180100042G', N'干衣机后板', N'干衣机后板', N'0', N'无库存', NULL, N'0180100042G', N'工程模', NULL, N'2022-9-3', N'30', N'瑞利杰', NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'185680', N'149', N'202211080052', N'第2序，长方孔冲头改为快换结构，新制抽
条，冲头、配割凹模镶件、配割固定板卸料
板，加工抽条槽固定孔导向孔挂槽等。', N'0180100342B', N'0180100342B', N'干衣机前板', N'干衣机前板', N'0', N'无库存', NULL, N'0180100342B', N'工程模', NULL, N'2022-11-15', N'30', N'瑞利杰', N'1.1000', N'0.5763', N'0.5200', N'最终客户完成模具验收后支付全款。胶南海尔洗衣机0180100342前板，海尔需要派生新料号改模，中标')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'186101', N'150', N'202211120030', N'5处冲孔修改为圆孔，增加2处冲孔;预计P2 新作零件20件；P3 新作零件6件，修改模板8块', N'9503/8583 前板', N'2118583/1579503', N'前板', N'前板', N'10700', N'正常消耗', NULL, N'20-08-05', N'工程模', NULL, N'20号前送样', N'5', N'瑞利杰', N'17000.0000', N'13688.0000', N'3312.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'186129', N'151', N'202211120045', N'增加附件由1274742派生到1305318', N'75E80GAVS ', N'1274742', N' 底座连接支架\RSAG8.038.8962\ROH', N' 底座连接支架', N'无', N'原机型正常使用', NULL, N'M210211', N'工程模', NULL, N'1', N'10', N'瑞利杰', N'11.2000', N'6.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'189480', N'152', N'202212220019', N'1处抽芽 1处冲孔增加；10处避位；预计新作零件8件，修改模板8块，修改零件4件', N'66L箱体右上加强件', N'2021689', N'加强件', N'加强件', N'20000', N'自然消耗', NULL, N'19-03-04', N'连续模', NULL, N'10', N'50', N'瑞利杰', N'0.9000', N'0.7458', N'0.1542', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'189483', N'153', N'202212220021', N'法兰孔直径加大至10.0；铆柱样式修改
预计：P2 修改模板5块，新作零件3件；P3 修改6件，新作10件', N'干衣机内桶法兰', N'2175080', N'干衣机内桶法兰', N'干衣机内桶法兰', N'0', N'自然消耗', NULL, N'M200066 ', N'工程模', NULL, N'10', N'50', N'客户', N'1.6000', N'1.0961', N'0.5039', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190157', N'154', N'202301030001', N'追加切边', N'JC61-04499A', N'JC61-04499A', N'JC61-04499A', N'JC61-04499A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'18-03-41', N'连续模', NULL, N'2022/01/10', N'根据客户要求提供', N'起和', N'0.0000', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190159', N'155', N'202301030002', N'增加孔位，更改型面', N'JC011001', N'JC011001', N'JC011001', N'JC011001', N'0', N'设变前库存消化', NULL, N'15-04-03', N'连续模', NULL, N'2021/11/30', N'根据客户要求提供', N'瑞利杰', N'4.5000', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190159', N'156', N'202301030003', N'增加孔位，更改型面', N'JC011625', N'JC011625', N'JC011625', N'JC011625', N'0', N'设变前库存消化', NULL, N'移管模具', N'连续模', NULL, N'2021/11/30', N'根据客户要求提供', N'瑞利杰', N'3.3000', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190616', N'157', N'202301090016', N'3处凸包修改；2处卡扣取消；5处刻印修改', N'32H1背板', N'JHD315H1H91-TXL1B1', N'JHD315H1H91-TXL1B1', N'背板', N'海信模具量产我司无库存', N'设变前库存消化', NULL, N'M220058', N'工程模', NULL, N'2022/08/25', N'根据客户要求提供', N'客户', N'1.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190616', N'158', N'202301090014', N'2处刻印取消；2处凸包加大移位；4处冲孔移位；2处抽芽移位；1处压平
边移位', N'40H1背板', N'JHD400H1F01-TXL1', N'JHD400H1F01-TXL1', N'背板', N'海信模具量产我司无库存', N'设变前库存消化', NULL, N'M220059', N'工程模', NULL, N'2022/08/29', N'根据客户要求提供', N'客户', N'2.9800', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190616', N'159', N'202301090015', N'P1 1处凸包成型更改 ：预估新作零件1件，修改模板5块；
P2 1处凸包整形更改 ： 预估新作零件2件，修改模板5块；
P3 1处预冲增加 ： 预估新作零件8件，修改模板7块；
P4 1处抽芽增加 ', N'40H1背板', N'JHD400H1F01-TXL1', N'JHD400H1F01-TXL1', N'背板', N'海信模具量产我司无库存', N'设变前库存消化', NULL, N'M220059', N'工程模', NULL, N'2022/11/28', N'根据客户要求提供', N'客户', N'3.4000', N'0.0000', NULL, N'二次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190756', N'160', N'202301110062', N'追加孔', N'2T1M7-00002', N'2T1M7-00002', N'Pillar-Left PAR 108', N'2T1M7-00002', N'新模具调试中没有库存', N'设变前库存消化', NULL, N'M220026', N'工程模', NULL, N'2023/2/10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.5050', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190756', N'161', N'202301110063', N'追加孔', N'2T1M3-00001', N'2T1M3-00001', N'Pillar-Left PAR 92', N'2T1M3-00001', N'新模具调试中没有库存', N'设变前库存消化', NULL, N'M220024', N'工程模', NULL, N'2023/02/10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.4250', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190757', N'162', N'202301110066', N'孔位置变更', N'2T1M7-00002', N'2T1M7-00002', N'Pillar-Left PAR 108', N'2T1M7-00002', N'新模具调试中没有库存', N'库存消化', NULL, N'M220026', N'工程模', NULL, N'2023/02/10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.5050', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190757', N'163', N'202301110067', N'孔位置变更', N'2T1M3-00001', N'2T1M3-00001', N'Pillar-Left PAR 92', N'2T1M3-00001', N'新模具调试中没有库存', N'库存消化', NULL, N'M220024', N'工程模', NULL, N'2023/02/10', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.4250', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'190781', N'164', N'202301120001', N'六角孔位置移动', N'BOB43967_001', N'BOB43967_001', N'BOB43967_001', N'BOB43967_001', N'客户量产我司无库存', N'设变前库存消化', NULL, N'M210202', N'工程模', NULL, N'2022/12/30', N'根据客户要求提供', N'客户', N'0.4000', N'0.5100', NULL, N'设变费用暂定4000元')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'191930', N'165', N'202302060021', N'模版修理
切边刀口崩缺： 新作冲头2件，刀口2件，吹气销1件，固定块1块；修改模板2块', N' JC61-06737A', N' JC61-06737A', N'模版修理', N' JC61-06737A', N'0', N'0', NULL, N' YGMJ-20230206-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'0.5500', N'0.5500', N'0.0000', N'客户业务费600元')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'192445', N'166', NULL, NULL, N'BCD-338IMJ6370020006D2211000020-001', N'2112918改为1993108', N'B04041394改为B04041372', N'后背板', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'4.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'192794', N'167', N'202302210038', N'平面度 à 改为轮廓度  /// 刻印 B à C 变更', N'JC61-08685A', N'JC61-08685A', N'JC61-08685A', N'JC61-08685A', N'9314', N'待定', NULL, N'18-12-29', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'0.0000', NULL, NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'192804', N'168', N'202302210052', N'新制冲头21支，慢丝加工 磨床加工', N'JC70-00539A ', N'JC70-00539A ', N'JC70-00539A ', N'JC70-00539A ', N'起和量产', N'我司无库存', NULL, N'YGMJ-20221117-1', N'连续模', NULL, N'设变已完成补提案', N'根据客户要求提供', N'起和', N'0.5000', N'0.3850', N'0.1150', N'“0”代表价格待定

客户业务费500元')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'192823', N'169', N'202302220009', N'4处增加冲孔 ，2处加折弯；1处百叶取消
P2 冲孔 ；预计修改模板5块，新做零件16件；
P3 折弯 ：预计修改模板5块，新作零件14件；
P4 P5 增加避位，修改模板2块', N'1963879
2313970', N'  7607024', N'C20015403', N'右侧板', N'0', N'设变前库存消化', NULL, N'YGMJ-20230222-01', N'工程模', NULL, N'D+5', N'根据客户要求提供', N'瑞利杰', N'1.0000', N'1.7063', NULL, N'“0”代表价格待定
价格执行三盛源价格')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'192877', N'170', N'202302220062', N'产品变更内容：长条凸包取消，翻孔取消，外形边减小，新作翻边2处，压平边位置移动10.0', N'W4A', N'2301052', N'左端板3P', N'左端板3P', N'客户新模', N'客户新模冲压件无库存', NULL, N'M220118', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'待定', N'3.5000', N'3.9776', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'193180', N'171', N'202302280033', N'产品折弯边 切边 外移：
P1 2处凸包1处翻边外移2.0；新作零件9件，修改模板3件；
P2：下料外形加大，整形凸包移位：新作零件5件，新作下模刀口板1块；修改模板2块；
P3：折弯 段曲 冲孔 外', N'86WR320', N'1307960', N'RSAG8.038.9537', N'音视频转接支架', N'0', N'设变前库存消化', NULL, N'M220132', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.8500', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'193180', N'172', N'202302280034', N'2处冲孔修改；预计新作了零件4件；修改模板2块，修改零件4件', N'86WR32A ', N'1274178', N'RSAG8.038.8924\中性\ROH
', N'金属支架', N'0', N'设变前库存消化', NULL, N'M210191', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.5300', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'193829', N'173', N'202303100012', N'P1：2处冲孔由12.55改为12.05 ；4个螺柱大小一致；
变更 1处刻印  新作零件5件，修改模板2块；
P2：2处铆螺柱变更  新作零件4件 
派生前零件保留，派生后所有做新件进行机种更换', N'TJ65M650', N'1249402', N'底座钣金支架
V1/C/121-2066', N'底座钣金支架', N'派生物料号：1311948 底座连接支架\121.2066-02\ROH', N'设变前正常生产
设变后为派生品', NULL, N'M200035', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.7050', N'7050.0000', N'0.0000', N'派生后为1311948 底座连接支架\121.2066-02\ROH')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'194255', N'174', N'202303180016', N'产品材质SECC更换为SGCC;
测量数据22处超差；
约60处成型做抛光TD处理
', N'JC61-05673A', N'JC61-05673A', N'JC61-05673A', N'JC61-05673A', N'起和量产模具我司无库存', N'起和量产模具', NULL, N'M220021', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'4.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'194256', N'175', N'202303180018', N'尺寸变更', N'JC61-08742A', N'JC61-08742A', N'JC61-08742A', N'JC61-08742A', N'起和量产模具', N'我司无库存', NULL, N'18-12-38', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'0.1400', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'194407', N'176', N'202303210022', N'处切边修改，4处段曲修改： 新作冲头8件，脱板入块 4件；下模入块8件； 
修改刻印一处；', N'5QJ90-00039', N'5QJ90-00039', N'5QJ90-00039', N'5QJ90-00039', N'起和量产', N'我司无库存', NULL, N'''20-06-14', N'连续模', NULL, N'2023.03.31', N'根据客户要求提供', N'起和', N'0.1400', N'0.1219', N'0.0181', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'194437', N'177', N'202303220008', N'修模', N'JC61-06813A_006.prt', N'JC61-06813A_006.prt', N'JC61-06813A_006.prt', N'JC61-06813A', N'起和量产', N'起和量产我司无库存', NULL, N'M220007', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'0.6780', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'194837', N'178', N'202303270017', N'增加40处散热孔；在P2 工序冲孔位置与脱料弹簧 ，导柱 等高套 等干涉；调整内容多；
预计 新作零件75件左右；修改8块板', N'2029765', N'B04091323', N'356压机后罩', N'356压机后罩', N'海汇量产模具我司无库存', N'海汇量产我司无库存', NULL, N'19-07-15', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'2.5000', N'2.5000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'194894', N'179', N'202303290065', N' 增加20处长条散热孔；
预估P3 修改模具：修改模板14块，新作零件28件', N'BCD-356W', N'2026546', N'ZB2230321086', N'压机托板', N'海汇量产模具我司无库存', N'海汇量产模具', NULL, N'19-07-17 ', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'3.0000', N'2.5538', N'0.4462', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'195613', N'180', N'202304070096', N'尺寸变更', N'可乐680', N'2110627', N'可乐680风扇电机支架', N'风扇电机支架', N'0', N'设变前库存消化', NULL, N'20-02-21', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'5.5800', NULL, NULL, N'设变前物料号：2127575
设变模具新制')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'195768', N'181', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'196300', N'182', N'202304200031', N'第1 、2序，优化模具边料出料方式，改为切条出料', N'M31122E2196A
M31122E2196B', N'M31122E2196A M31122E2196B', N'M31122E2196A
M31122E2196B', N'''0180100669', N'无库存', N'移管模具先改模具后量产', NULL, N'YGMJ20230420-01', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'2.0000', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'196436', N'183', N'202304230001', N'模具修理', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEFT', N'JC61-08567A', N'起和量产', N'起和量产模具', NULL, N'M210216', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'0.0000', N'0.0000', NULL, N'待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'184', N'202304010034', N'1工程模板变形，更换模板    
2工程模板变形，冲头刀口挖镶件新作。   
3工程更换五金件新做内定位,刀口冲头新作。
4工程OK                                  ', N'A7971004', N'A7971004', N'BOTTOM PLATE', N'A7971004', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-1', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'9.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'185', N'202304010035', N'1工程模板开裂 更换模板 刀口冲头挖镶块，内导套内导柱新作。             
  2工程滑块裂 新作滑块，折弯块拉毛新作。', N'A7971370', N'A7971370', N'MOUNTING PLATE', N'A7971370', N'模具整改', N'模具整改', NULL, N'15-10-32', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'4.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'186', N'202304010036', N'1工程刀口冲头挖镶件，上模板开裂新作。                                              2工程折弯块新作                           ', N'A7971371', N'A7971371', N'BKT:MFP PCB', N'A7971371', N'模具整改', N'模具整改', NULL, N'15-10-33 ', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'4.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'187', N'202304010037', N'整改', N'A7AH1000', N'A7AH1000', N'FRAME', N'A7AH1000', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-2', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'26.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'188', N'202304010038', N'1工程更换导柱刀口冲头新作         
  2工程下模新作上模保留但是冲头交换（下模板，下模座下垫板开裂冲头固定板 导向板 新作）                                ', N'A7AH1001', N'A7AH1001', N'REINFORCE PLATE', N'A7AH1001', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-3', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'34.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'189', N'202304010039', N'1工程刀口冲头新作交换下模板开裂交换                                               
 2工程冲头模损交换                        ', N'A7AH1010', N'A7AH1010', N'BASE FRAME', N'A7AH1010', N'模具整改', N'模具整改', NULL, N'14-09-35', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'8.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'190', N'202304010041', N'整改', N'A7AH1011', N'A7AH1011', N'PEINFORCE PLATE', N'A7AH1011', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-4', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'9.4000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'191', N'202304010042', N'1工程刀口冲头新作，压毛边新作，内导柱新作                                        
2工程折弯弓交换，内导柱更换         
3工程折弯弓新作  内导柱新', N'A7AH1211', N'A7AH1211', N'RAIL LEFT', N'A7AH1211', N'模具整改', N'模具整改', NULL, N'14-09-03', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'2.7000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'192', N'202304010044', N'滑块新作，刀口 冲头新作', N'A7AH1310', N'A7AH1310', N'BRACKET:HDD', N'A7AH1310', N'模具整改', N'模具整改', NULL, N'17-02-04', N'连续模', NULL, N'D+10', N'4月末', N'瑞利杰', N'1.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'193', N'202304010045', N' 刀口 冲头新作 折弯块新作，内导柱新作', N'A7AH1323', N'A7AH1323', N'MOUNTING PLATE', N'A7AH1323', N'模具整改', N'模具整改', NULL, N'14-10-34', N'连续模', NULL, N'D+10', N'4月末', N'瑞利杰', N'0.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'194', N'202304010046', N'刀口冲头新作，内导柱新作', N'A7AH6043', N'A7AH6043', N'COVER', N'A7AH6043', N'模具整改', N'模具整改', NULL, N'18-07-09', N'连续模', NULL, N'D+10', N'4月末', N'瑞利杰', N'0.7000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'195', N'202304010047', N'整改', N'A7AH6226', N'A7AH6226', N'MOUNTING PLATE', N'A7AH6226', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-5', N'--', NULL, N'D+10', N'4月末', N'瑞利杰', N'0.9000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'196', N'202304010048', N'整改', N'A7AH6227', N'A7AH6227', N'ADJUSTING PLATE', N'A7AH6227', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-6', N'--', NULL, N'D+10', N'4月末', N'瑞利杰', N'0.5000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'197', N'202304010049', N'整改', N'A7AH6232', N'A7AH6232', N'Rall/Left', N'A7AH6232', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-7', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'0.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'198', N'202304010050', N'1工程刀口冲头新作折弯弓新作内导柱更换                                            
 2工程下模BN压毛边镶件新作', N'A7AH7061', N'A7AH7061', N'ADJUSTING PLATE', N'A7AH7061', N'模具整改', N'模具整改', NULL, N'14-09-13', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'1.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'199', N'202304010051', N'刀口冲头新作 折块新作', N'A7AH7096', N'A7AH7096', N'EARTH PLATE:REGIST', N'A7AH7096', N'模具整改', N'模具整改', NULL, N'17-02-06', N'连续模', NULL, N'D+10', N'4月末', N'瑞利杰', N'0.6000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'200', N'202304010053', N'整改', N'A7AH7097', N'A7AH7097', N'GROUND:PLATE:REGIST', N'A7AH7097', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-8', N'--', NULL, N'D+10', N'4月末', N'瑞利杰', N'0.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'201', N'202304010054', N'1工程刀口冲头新作内导柱更换模板开裂挖镶件修补下模板                           
 2工程内导柱新作折弯弓新作', N'IC011008', N'IC011008', N'TOP PLATE', N'IC011008', N'模具整改', N'模具整改', NULL, N'16-05-28', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'3.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198341', N'202', N'202304010055', N'1工程刀口冲头新作内导柱更换模板开裂挖镶件修补下模板                           
 2工程内导柱新作折弯弓新作', N'ZC011702', N'ZC011702', N'PLATE GROUND SCANNER', N'ZC011702', N'模具整改', N'模具整改', NULL, N'YGMJ20230401-9', N'工程模', NULL, N'D+10', N'4月末', N'瑞利杰', N'2.2000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198344', N'203', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198344', N'204', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198344', N'205', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198344', N'206', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198479', N'207', N'202305120019', N'内胆后背避让口加大，内胆底板避
让口加大', N'SC/SR-7
00', N'IMJ6370010015D23 04000004-001', N'L04021148', N'内胆底板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ-20230512-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.3500', N'1.1639', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'198479', N'208', N'202305120020', N'内胆后背避让口加大，内胆底板避
让口加大', N'SC/SR-7
00', N'IMJ6370010015D23 04000004-002', N'L04021149', N'内胆围板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ-20230512-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.3500', N'1.1639', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'199046', N'209', N'202305220052', N'4个转角，切边改压平边', N'550', N'2265285', N'LX-00038467-014 
X04020333', N'后盖板', N'1000', N'设变前库存消化', NULL, N'M220013', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'2.2000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'199100', N'210', N'202305230031', N'冲头磨损
入块磨损产生毛刺', N'JC70-00539A', N'JC70-00539A', N'ELECTRODE-OPC', N'JC70-00539A', N'起和量产我司无库存', N'起和量产', NULL, N'M210106', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'0.0000', NULL, NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'200216', N'211', N'202306120008', N'1处折弯增加60度压平，增加1处线夹；预计新作零件36件，修改模板26块板', N'W1P', N'1546682', N'1546682', N'电机支架', N'0', N'设变前库存消化', NULL, N'YGMJ20230612', N'连续模', NULL, N'2023/06/25', N'根据客户要求提供', N'瑞利杰', N'2.5000', N'3.5030', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'200340', N'212', N'202306140026', N'修毛刺', N'JC61-08563A', N'JC61-08563A', N'BRACKET DRIVE-MAIN', N'JC61-08563A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'M210217', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'0.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'200490', N'213', N'202306160056', N'增加冲孔 ,更改前后孔能通用 ；预计每套模具新作零件22件，修改模板7块
设变前后有17处冲孔，需要调整，', N'SC-680WL_AHP可口可乐项目5组', N'2244253', N'L04060217', N'下前梁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210171', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.2400', N'1.7063', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'200490', N'214', N'202306160057', N'增加冲孔 ,更改前后孔能通用 ；预计每套模具新作零件14件，修改模板7块
有3处冲孔，需要调整，与模座弹簧孔有干涉，', N'SC-680WL_AHP可口可乐项目5组', N'2244255', N'L04051701', N'下前梁加强铁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210172', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.1400', N'1.6046', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'201269', N'215', N'202307030016', N'1、7个孔下移4mm，删除5个孔
2、具体结构参照三维图档', N'SC-800', N'2234013', N'IMJ6370010015D2306000017-001', N'下前梁', N'客户量产，我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20230703-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.0000', N'1.3560', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'201513', N'216', N'202307030025', N'1处刻印取消 ，6处冲孔移位
预计 新作零件 12件，修改模板9块', N'SC-620', N'2304414', N' L04011528  ', N'压缩机支撑板', N'客户量产，我司无库存', N'客户量产，我司无库存', NULL, N'YGMJ-20230703-02', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.5000', N'1.4577', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'201513', N'217', N'202307030026', N'增加2处冲孔 1处切角冲孔
预计线体模具  新作零件 7件，修改模板6块', N'SC-620', N'2298381         2298378', N' L04011528  ', N'侧板（左右））', N'客户量产，我司无库存', N'客户量产，我司无库存', NULL, N'YGMJ-20230703-03', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'2.0000', N'1.8758', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'201516', N'218', N'202307060014', N'1、将右下角竖向腰孔改为直径为4.3的圆孔
2、同步将左下角竖向腰孔改为横向腰孔', N'BCD-356W', N'2029765', N'IMJ6370020023D2306000010-001', N'压缩机后罩', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'19-07-15', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.5500', N'0.6554', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'201763', N'219', N'202307100024', N'新作22件 ；修改模板4块--慢丝加工 磨床NC加工）
', N'JC61-08305A', N'JC61-08305A', N'JC61-08305A', N'JC61-08305A', N'起和量产模具我司无库存', N'起和量产模具我司无库存', NULL, N'17-05-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'1.7000', N'1.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'202984', N'220', N'202307150069', N'上模冲头更换，脱料板 固定板重新加工下模镶件更换 漏料加大', N'干衣机', N'2175080', N'法兰盘', N'2175080', N'欧迪亚克量产我司无库存', N'欧迪亚克量产我司无库存', NULL, N'M200066', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.7000', N'1.4351', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203253', N'221', N'202307150091', N'修模（产品毛刺）', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEFT', N'JC61-08567A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'M210216', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'1.3000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203569', N'222', N'202307280023', N'P1 P2 P3 P4 优化模具边料出料方式 改为切条出料，将模具改为适合自动化加工生线要求', N'前法兰', N'0180100664', N'前法兰', N'前法兰', N'设变前后产品不变，正常使用', N'正常消化', NULL, N'YGMJ-20230728-01', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'3.0000', NULL, NULL, N'胶南海尔洗衣机')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203625', N'223', N'202307290035', N'产品材质SECC更换为SGCC;
测量数据4处超差；', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEET', N'JC61-08567A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'M210185', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'0.9000', N'0.8400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203638', N'224', N'202307290047', N'增增加两处直径3.2的孔', N'54L加强件', N'2145435', N'IMJ6370020008D2307000013-001;', N'前下加强件', N'欧迪亚克量产，我司无库存', N'欧迪亚克量产，我司无库存', NULL, N'YGMJ20230729-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.1000', N'1.1752', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203769', N'225', N'202308010045', N'取消2处凸包 ，取消1处翻孔，5处切边缺口改小；2处翻边孔互换位置', N'BD-366', N'2330466', N'L04040500 ', N'箱底板', N'新开模具，还没有量产，无库存', N'新开模具，还没有量产，无库存', NULL, N'M230148', N'工程模', NULL, N'D+12', N'根据客户要求提供', N'客户', N'2.8000', N'3.1302', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203940', N'226', N'202308030008', N'7处冲孔 增加； 
预计  P3: 新作零件 21件 ，修改模板零件 12块；共计7套模具试模', N'55R7K', N'1313342', N'金属支架\RSAG8.038.9676\中性\ROH
', N'金属支架', N'新模设变无库存', N'新模设变无库存', NULL, N'M230128', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.8758', N'1.8758', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203940', N'227', N'202308030010', N'2处切边修改； P3 新作零件6件，修改模板6块;共计5套模具试模', N'55R7K', N'1313294', N'金属支架\RSAG8.038.9669\中性\ROH
', N'金属支架', N'新模设变无库存', N'新模设变无库存', NULL, N'M230130', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.8927', N'0.8927', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'203942', N'228', N'202308030017', N'中间压型降低3mm', N'后板', N'0180100669', N'XD-MJBG052031-1122E2196', N'后板', N'166', N'设变前库存消化', NULL, N'M31122E2196', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.8000', N'2.8024', NULL, N'“0”代表 待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'204204', N'229', N'202308080025', N'产品多处毛刺 （需要新制 冲头23支，慢丝加工 磨床NC加工）', N'JC61-05700A', N'JC61-05700A', N'JC61-05700A', N'JC61-05700A', N'起和设变我司无库存', N'起和设变我司无库存', NULL, N'20-05-10', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'1.4500', N'1.6300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'204363', N'230', N'202308110042', N'产品多处毛刺 （需要新制 冲头26支，慢丝加工 磨床加工） 
', N' JC61-04439A', N' JC61-04439A', N' JC61-04439A', N' JC61-04439A', N'起和设变我司无库存', N'起和设变我司无库存', NULL, N'18-03-43', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'1.4000', N'1.1500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'204409', N'231', N'202308120015', N'新增压线根部尺寸调整为3.4mm', N'W1P 电机支架', N'1546682', N'风支线夹', N'风支线夹', N'0', N'设变前库存消化', NULL, N'YGMJ20230612', N'连续模', NULL, N'2023/8/5', N'根据客户要求提供', N'瑞利杰', N'0.0000', NULL, NULL, N'“0”代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'204784', N'232', N'202308210025', N'产品C面孔位超差改模', N'706前板', N'0180100706', N'0180100706', N'0180100706', N'0', N'设变前库存消化', NULL, N'M31121D9897A', N'工程模', NULL, N'D+1', N'根据客户要提供', N'瑞利杰', N'0.0000', NULL, NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205170', N'233', N'202308280010', N'产品外形局部加大0.5； P1 切边外形加大，预计修改模板4件，新作零件2件；
P2 压毛边位置调整，修改模板3块， ', N'BCD-275W/280W/315W/356W系列产品中铰链部件', N'2229325', N'LX-00034620-001', N'中铰链部件 B01081786', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210095', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'1.5000', N'1.5481', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205211', N'234', N'202308280029', N'1处切边移位20.0；P1 预计修改模板8块板，新作零件8件
 P2 修改模板4块，新作零件2件
', N'电源板固定支架', N'1867527', N'IMJ6370020008D2308000010-001', N'电源板固定支架', N'0', N'设变前库存消化', NULL, N'16-01-31', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'1.1000', N'1.4690', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205271', N'235', N'202308290046', N'1：取消2处凸包 ，2处翻孔做单选，1处凸包还原；4处切边修改；2处局部折弯移位
2：2处夹角切边修改，折弯调整
P1 取消2处凸包，还原一处凸包；
P2 1处翻边还原；4处切边修改--预计修改模板零', N'BD-366', N'2330466', N'L04040500 ', N'箱底板', N'新模', N'新模', NULL, N'M230148', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'2.4400', N'2.4409', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205586', N'236', N'202309020001', N'增加3处抽芽 2处铆螺柱，4处刻印;', N'88L8K', N'1309890', N'RSAG8.038.9602
08-电源板支架', N'电源板支架', N'0', N'设变前库存消化', NULL, N'M230074', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'3.0058', N'3.0058', NULL, N'设变后派生物料号1318691 ')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205586', N'239', N'202309020013', N'6处刻印增加；1处刻印移位；1处冲孔修改大小', N'55R7K', N'1313294', N'金属支架\RSAG8.038.9669\中性\ROH
', N'金属支架', N'0', N'设变前库存消化', NULL, N'M230130', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.1300', N'1.1300', NULL, N'二次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205622', N'240', N'202309040003', N'红色框中四角边切边调整', N'SC-728项目第五批模具招标-5组', N'2334774', N'L04040502', N'箱顶板', N'新品改模无库存', N'新品改模', NULL, N'M230164', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'1.5000', N'1.3899', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205622', N'241', N'202309040004', N'孔改为直径3.0， 折边缩小', N'SC-728项目第五批模具招标-5组', N'2293954', N'L04040477', N'箱底板', N'新品改模无库存', N'新品改模', NULL, N'M230163', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'0.9000', N'0.9831', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205853', N'242', N'202309080030', N'模具改不覆膜', N'D7975前板', N'0180100631', N'CF067S002', N'D7975前板', N'0', N'设变前库存正常消化', NULL, N'M3DB03D79750', N'工程模', NULL, N'2023/9/7', N'根据客户要求提供', N'瑞利杰', N'18.6000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'205853', N'243', N'202309080031', N'模具改不覆膜', N'9897前板', N'0180100706', N'CF067S002', N'9897前板', N'0', N'设变前库存正常消化', NULL, N'M3DB02D98970', N'工程模', NULL, N'2023/12/9', N'根据客户要求提供', N'瑞利杰', N'19.4000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206275', N'244', N'202309180017', N'1处 加缺口 ，做快换
P1: 1处冲孔修改 修改模板5块，新制零件8件', N'B04041389', N'2026448', N'IMJ6370020023D2308000018-002', N'后背板', N'万沅量产，我司无库存', N'万沅量产，我司无库存', NULL, N'YGMJ-20230918-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.5000', N'0.9831', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'245', N'202309190028', N'新增定位，更换氮气弹簧，普通弹簧全部更换，成型块更换，模具重新研配抛光', N'X04030146', N'X04030146', N'IMJ6370010005D2209000005-007', N'内筒前盖', N'0', N'改模已完成 
 补提案', NULL, N'20230919-1', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.9000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'246', N'202309190029', N'模板重新加工研配，模具重新研配抛光去毛刺，更换弹簧', N'X04010123', N'X04010123', N'IMJ6370010005D2209000005-003', N'加强件/后上', N'0', N'改模已完成 
 补提案', NULL, N'20230919-2', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'247', N'202309190030', N'更换氮气弹簧，模具重新调整模高和大小，冲头重新更换，模具重新研配抛光', N'X04020116', N'X04020116', N'IMJ6370010005D2209000005-010', N'前板/S-E外观', N'0', N'改模已完成 
 补提案', NULL, N'20230919-3', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'10.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'248', N'202309190032', N'模座重新研配，凹模套重新更换，模具重新研配抛光去毛刺', N'X04010118', N'X04010118', N'IMJ6370010005D2209000005-001', N'加强件左下/右下', N'0', N'改模已完成 
 补提案', NULL, N'20230919-4', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.4000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'249', N'202309190033', N'模板镶拼处理，重新研配抛光，部分切刀重新研配，模具重新研配抛光', N'X04010119', N'X04010119', N'IMJ6370010005D2209000005-005', N'加强件/前下', N'0', N'改模已完成 
 补提案', NULL, N'20230919-5', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.9000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'250', N'202309190034', N'新增导柱，增加内脱弹簧，重新研配模具', N'X04050178', N'X04050178', N'IMJ6370010005D2209000005-004', N'弹簧垫圈', N'0', N'改模已完成 
 补提案', NULL, N'20230919-6', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.4000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'251', N'202309190035', N'下模板重新加工研配，增加四个导柱导套，更换压料板，模具重新研配抛光去毛', N'X04010116', N'X04010116', N'IMJ6370010005D2209000005-002', N'加强件左上/右上', N'0', N'改模已完成 
 补提案', NULL, N'20230919-7', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'252', N'202309190036', N'模具重新研配抛光，模具重新加工研配，滚珠导柱和弹簧重新更换', N'X04010122', N'X04010122', N'IMJ6370010005D2209000005-006', N'连接板', N'0', N'改模已完成 
 补提案', NULL, N'20230919-8', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'253', N'202309190037', N'模具重新研配抛光，模具重新加工研配，导柱和弹簧重新更换', N'X04010162', N'X04010162', N'IMJ6370010005D2209000005-008', N'加强件/前上', N'0', N'改模已完成 
 补提案', NULL, N'20230919-9', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206318', N'254', N'202309190038', N'更换氮气弹簧，增加上料筋，模具重新调整模高和大小，冲头重新更换，模具重新研配抛光', N'X04020168', N'X04020168', N'IMJ6370010005D2209000005-009', N'前板/U外观', N'0', N'改模已完成 
 补提案', NULL, N'20230919-10', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'13.0000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'206547', N'255', N'202309230022', N'接地标志改模', N'波轮510和NB530', N'X04010367 X04010381', N'上下连接板', N'上下连接板', N'新移管模具', N'新移管模具未量产无库存', NULL, N'YGMJ-20230923-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.0000', NULL, NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'208256', N'256', N'202310060024', N'红框处孔直径由4mm改为3.5mm', N'SC-620 立柜  7组', N'2336231', N'IMJ6370010015D2305000010-006', N'加强铁', N'新模未量产', N'新模具未量产', NULL, N'M230159', N'工程模', NULL, N'D+8', N'根据客户要求提供', N'客户', N'0.7000', N'0.6893', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'208256', N'257', N'202310060025', N'加强铁两侧增加4处凸点如图红圈内', N'BCD-260W日本项目模具招标13组', N'2333797', N'B04081351 ', N'中前梁加强铁', N'新模未量产', N'新模具未量产', NULL, N'M230145', N'连续模', NULL, N'D+8', N'根据客户要求提供', N'客户', N'0.7458', N'0.7458', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'208357', N'258', N'202310090009', N'1.增加孔；2.左右折边结构调整', N'SC-680WL_AHP可口可乐项目5组', N'2244255', N'L04051701', N'下前梁加强铁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210172', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'2.7500', N'0.5530', NULL, N'接客户通知后进行')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'208357', N'259', N'202310090007', N'1.增加孔；2.左右折边结构调整', N'SC-680WL_AHP可口可乐项目5组', N'2244256', N'L04051702', N'下前梁加强铁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210173', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'2.0000', N'0.5530', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'208631', N'260', N'202310160022', N'10mm处增加一排孔位，两排孔做快环结构', N'SC700', N'2245902', N'L04021145', N'内胆顶板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20231016-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.9000', N'1.3504', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'208836', N'261', N'202310200003', N'派生一处翻边移位13.0；设变前后保留互换', N'箱底板\L04040362\BD-297/HC(EO) ', N'2142812', N'IMJ6370020020D2309000001-001', N'箱底板', N'海汇量产我司无库存', N'海汇量产我司无库存', NULL, N'20-06-12', N'工程模', NULL, N'D+12', N'根据客户要求提供', N'客户', N'2.8000', N'1.9775', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209075', N'262', N'202310250022', N'1、四处折弯取消
2、三处腰孔由3mm，改为3.4mm
3、左右镜像增加定位过孔', N'55R7K', N'1313295', N'金属支架\RSAG8.038.9670\中性\ROH
', N'金属支架', N'设变前无库存', N'设变前无库存', NULL, N'M230129', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.2900', N'1.2900', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209075', N'263', N'202310250023', N'1、四处折弯取消
2、三处腰孔由3mm，改为3.4mm
3、左右镜像增加定位过孔', N'55R7K', N'1313296', N'金属支架\RSAG8.038.9671\中性\ROH
', N'金属支架', N'设变前无库存', N'设变前无库存', NULL, N'M230131', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'1.2900', N'1.2900', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209075', N'264', N'202310250024', N'26处切边 冲孔 翻边 修改； ', N'55R7K', N'1313342', N'金属支架\RSAG8.038.9676\中性\ROH
', N'金属支架', N'设变前无库存', N'设变前无库存', NULL, N'M230128', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'4.4000', N'4.4000', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209214', N'265', N'202310250010', N'如图所示外壳与拉手装配处加高0.8MM,对应冲头模具减少0.8，并将冲头换为可拆卸快换', N'205ZMSM门外壳', N'22031992203146', N'L04100754
L04100753', N'门外壳', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20231025-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'2.0000', N'1.4577', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209365', N'266', N'202310310015', N'更改一处切边；模具需更改6块模板，新制2件入块。', N'BCD-628', N'2225918', N'LX-00034600-012', N'抽屉装饰块新开模2', N'海汇量产我司无库存', N'海汇量产我司无库存', NULL, N'M210099', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.0000', N'0.5820', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209445', N'267', N'202311010005', N'取消图中红色卡勾部分', N'W2N', N'2083386', N'W2N面板', N'面板', N'1000', N'正常消化', NULL, N'YGMJ20231101', N'工程模', NULL, N'2023-11-6', N'0', N'瑞利杰', N'0.7000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209465', N'268', N'202311010022', N'取消图中红色卡勾部分', N'W2N', N'2083386', N'W2N面板', N'面板', N'1000', N'正常消化', NULL, N'YGMJ20231101', N'工程模', NULL, N'2023-11-6', N'0', N'瑞利杰', N'0.7000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209609', N'269', N'202311040022', N'P2 下料冲孔--设变改模
P7 铆接加大附件--新开模具', N'前板', N'2096518', N'前板\北斗\X04020218\PCM
', N'X04020218', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M220001', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'瑞利杰', N'9.5000', N'7.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209614', N'270', N'202311040027', N'1、箱顶板改模2、新开一套不锈钢弹片下料模
3、新开一套不锈钢挡片铆合模 免费', N'2334774', N'2334774 ', N'2334774 附件 ', N'箱顶板', N'0', N'设变前库存消化', NULL, N'M230213', N'连续模', NULL, N'D+25', N'根据客户要求提供', N'瑞利杰', N'2.8000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'209941', N'271', N'202311110005', N'止裂槽减小', N'   防护罩', N'1922043', N' 防护罩', N'防护罩', N'0', N'正常消化', NULL, N'M210162', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.0000', NULL, NULL, N'0 代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210091', N'272', N'202311140021', N'产品2处材料切短，与之前做互换；
P1 切边 修改；预计修改模板5块，新作零件10件
P2 外定位位置修改，预计 新作零件2件', N'C500 门框', N'C08029006', N'C08029006', N'门壳', N'0', N'设变前库存消化', NULL, N'YGMJ20231114', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.9000', N'0.8362', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210286', N'273', N'202311180021', N'1处冲孔修改；预计 修改模板5块；新制零件2件', N'2255981', N'2255981', N'
L04021203
IMJ6370020020D2311000003-001', N'内胆围板', N'0', N'海汇量产我司无库存', NULL, N'YGMJ20231118', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'1.2000', N'0.4803', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210470', N'274', N'202311220010', N'毛刺改善及修理板裂', N' JC61-08311A', N' JC61-08311A', N' JC61-08311A', N' JC61-08311A', N'起和量产我司无库存', N'起和量产模具我司无库存', NULL, N'17-05-02', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'1.8500', N'0.7684', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210581', N'275', N'202311240024', N'①第一序 新制夹板 ，冲头 、刀口 零件
新制
②第二序 前后折弯做负角活动折弯冲；
更改外定位方式
③第四序 增加内定位', N'Y301&B310 ', N'3254848   3240664 ', N'Y301&B310 门壳', N'门壳', N'0', N'消化', NULL, N'YGMJ20231123', N'工程模', NULL, N'D+6', N'根据客户要求提供', N'瑞利杰', N'2.7000', N'3.8985', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'276', N'202311270040', N'3处冲孔增加，2处压线移位，3处冲孔取消，转角挤料，产品借边凸包拉料切边不齐。', N'C1K变频窗机&W4A项目', N'2350424', N'C23015001-04', N'外壳', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230180', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'2.4634', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'277', N'202311270036', N'进风口方向旋转180°', N'C1K变频窗机&W4A项目', N'2331328', N'C23014601-04', N'右侧板上', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230181', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'0.7571', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'278', N'202311270030', N'增加两处凸包 修改切边。 ', N'C1K变频窗机&W4A项目', N'2331335', N'C23014701-04', N'维修板上', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230182', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'2.1504', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'279', N'202311270041', N'增加3处冲孔 ，2处冲孔移位，3处凸包加大。', N'C1K变频窗机&W4A项目', N'2350424', N'C23014901-04', N'底座', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230183', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'4.3957', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'280', N'202311270042', N'增加2处凸包 ，取消2处冲孔', N'C1K变频窗机&W4A项目', N'2350430', N'C23015101', N'连接板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230184', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'0.7910', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'281', N'202311270043', N'一处凸包移位 ，增加1处冲孔。', N'C1K变频窗机&W4A项目', N'2350431', N'C23015201', N'连接板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230185', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'1.2769', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'282', N'202311270044', N'9处冲孔修改位置，6处冲孔增加 ，2处凸包增加', N'C1K变频窗机&W4A项目', N'2350433', N'C23015301-04', N'隔板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230186', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'4.4861', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210716', N'283', N'202311270045', N'2处冲孔修改位置，1处凸包修改。', N'C1K变频窗机&W4A项目', N'2350438', N'C23015401-04', N'顶板', N'客户量产我司无库存', N'库存', NULL, N'M230187', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'2.5877', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210791', N'284', N'202311290002', N'增加两处固定孔：修改模板8件，新制入块20件。', N'SC-800', N'2224570', N'L04051675', N'底部加强铁左', N'利浩量产我司无库存', N'利浩量产我司无库存', NULL, N'YGMJ20231129', N'连续模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'1.6000', N'1.2543', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210845', N'285', N'202311290020', N'螺柱直径15改为16.5
预计：P3  ，新作零件2件,顶杆2件； ', N'干衣机', N'2175080', N'IMJ6370020008D2309000020-001
X04030468', N'2175080', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M200066', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'0.4000', N'0.4068', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210915', N'286', N'202311300036', N'4个卡爪取消，4处冲孔修改直径', N'轴承座', N'X04030561', N'轴承座', N'轴承座', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M220087', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'待定', N'2.0000', N'1.6159', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'210916', N'287', N'202311300039', N'2处冲孔快换，1处切边快换；
P2 冲孔修改 ，预计修改模板8块，新制零件16件
P3~6 内定位修改 ，预计修改模板6块，新制零件12件', N'干衣机SE前板', N'2269046', N'干衣机SE前板', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20231130', N'工程模', NULL, N'D+10', N'根据客户要求提供', N'客户', N'4.2000', N'3.5482', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'211496', N'288', N'202312110038', N'折弯位置增加成型缺口；预计修改模板2块，修改零件2件，新制零件2件
凸包成型局部修改，预计修改模板及零件7块；新制2件', N'54L&58L&60L&66L&76L右下加强件改模招标', N'1973057', N'1973057', N'右下加强件', N'0', N'设变前库存消化', NULL, N'18-03-39', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.6328', N'0.8814', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'211496', N'289', N'202312110039', N'折弯位置增加成型缺口；预计修改模板2块，修改零件2件，新制零件2件
凸包成型局部修改，预计修改模板及零件7块；新制2件', N'54L&58L&60L&66L&76L右下加强件改模招标', N'2021680   2021684', N'X04010374 ', N'侧下左/右加强件', N'0', N'设变前库存消化', NULL, N'19-03-05', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.6328', N'0.8814', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'211496', N'290', N'202312110040', N'折弯位置增加成型缺口；预计修改模板2块，修改零件6件，新制零件2件
凸包成型局部修改，预计修改模板及零件10块；新制2件', N'54L&58L&60L&66L&76L右下加强件改模招标', N'2312592', N'X04010520', N'加强件右下', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230019', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.6328', N'1.0509', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'211496', N'291', N'202312110045', N'折弯位置增加成型缺口；预计修改模板2块，修改零件6件，新制零件2件
凸包成型局部修改，预计修改模板及零件10块；新制2件', N'54L&58L&60L&66L&76L右下加强件改模招标', N'2031428      2031429', N'X0401391', N'侧下左/右加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20231211-01', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.6328', N'1.0509', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'211496', N'292', N'202312110041', N'折弯位置增加成型缺口；预计修改模板2块，修改零件6件，新制零件2件
凸包成型局部修改，预计修改模板及零件10块；新制2件', N'54L&58L&60L&66L&76L右下加强件改模招标', N'2145433  2145434', N'X04010430 ', N'侧下左/右加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20231211-02', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.6328', N'1.0509', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'214818', N'293', N'202312180037', N'新制模板', N'518WK门壳', N'18686571917747', N'518WK门壳', N'LX-00031734 B04101528/B04102649', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210068', N'工程模', NULL, N'D+8', N'根据客户要求提供', N'客户', N'0.4200', N'0.4200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215155', N'294', N'202312270034', N'增加1处6.0冲孔，3处切边修改；
修改模板 9块，新制零件 5件', N'HD80-A82', N'0180100042G', N'0180100042', N'后板', N'0', N'设变前库存消化', NULL, N'M3CB02D83330', N'连续模', NULL, N'D+20', N'根据客户要求提供', N'瑞利杰', N'0.8500', N'0.6780', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215466', N'295', N'202401030019', N'C23014901~4 C1K _2350424(R) 2354435(L)_ 底座 模具开发 共模
P2:落冲--增加机种互换
P4:冲侧孔、冲压机孔--增加机种互换', N'C1K变频窗机&W4A项目', N'2350424', N'C23014901-04', N'底座', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230183', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', NULL, NULL, N'一次设变
“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215466', N'296', N'202401030014', N'2处切边修改，1处抽芽取消
P2  切边修改；修改模板9块，新制零4件；
P3 取消抽芽1处', N'C1K变频窗机&W4A项目', N'2350424', N'C23015001-04', N'外壳', N'客户量产我司无库存客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230180', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'1.2769', NULL, N'二次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215466', N'297', N'202401030015', N'P1修改模板3件，新制入块5件。 
P2修改模板2件，新制入块1件。 
P3修改模板2件，新制入块1件。
P4修改模板4件，新制入块11件', N'C1K变频窗机&W4A项目', N'2350424', N'C23014901-04', N'底座', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230183', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'3.4239', NULL, N'三次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215466', N'298', N'202401030016', N'一处凸包移位 ，增加1处冲孔。
修改模板零件 10块，修改零8件； 新制零10件；', N'C1K变频窗机&W4A项目', N'2350431', N'C23015201', N'连接板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230185', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'1.3673', NULL, N'二次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215466', N'299', N'202401030017', N'1处冲孔增加 ，4处凸包增加。
P1 修改凸包 ；修改模板3块，新制零12件；
P2 冲孔 凸包让位  ；修改模板9块，新制零6件
P3 P4  凸包让位； 修改模板2块  ', N'C1K变频窗机&W4A项目', N'2350433', N'C23015301-04', N'隔板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230186', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'2.4973', NULL, N'二次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215466', N'300', N'202401030018', N'1处凸包修改。
P1 修改凸包 ；修改模板11块，新制零5件；', N'C1K变频窗机&W4A项目', N'2350438', N'C23015401-04', N'顶板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230187', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'1.2656', NULL, N'二次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215593', N'301', N'202401050008', N'产品图示位置增加一处避让', N'智炫 9组', N'2341604 2341605', N'ZB2230703029
ZB2230703030', N'加强件左下/右下', N'新品无库存', N'库存消化', NULL, N'M230167', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.2430', N'0.8814', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215593', N'302', N'202401050013', N'增加一处冲孔', N'智炫 7组', N'23241587 ', N'前板', N'前板', N'新品无库存', N'库存消化', NULL, N'M230169', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.5820', N'1.3165', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215593', N'303', N'202401050014', N'1、取消1处冲孔，增加3处冲孔
2、增加4处避位孔', N'前板', N'2352393 ', N'前板', N'前板', N'新品无库存', N'库存消化', NULL, N'M230191', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'2.2035', N'1.8363', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215603', N'304', N'202401060019', N'6处凸包修改，2处铆接位置修改，2处切边修改', N'前板', N'0180100706', N'MJBG055826', N'前板', N'0', N'消化', NULL, N'M3CB03D9897', N'工程模', NULL, N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.9000', N'4.2488', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215677', N'305', N'202401080034', N'设变不进行，只收取费用', NULL, N'2301023', N'2301023', N'底座脚', N'0', N'消化', NULL, N'YGMJ20240108-01', N'--', NULL, N'D+7', N'0', N'客户', N'0.5000', N'0.0000', N'0.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'215808', N'306', N'202401110020', N'铆柱位置进行调整
柱子移动0.5mm', N'VL7N新品招标', N'1320959', N'金属支架\RSAG8.038.8214\中性\ROH\X1
', N'金属支架', N'新品未量产', N'消化', NULL, N'M230241', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.1808', NULL, N'“0”代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216047', N'307', N'202401160049', N'P2-2处切边修改，预计修改模板5块板，新制零件6件；
P3-3处切边修改，预计修改模板5快板，新制零件9件；', N'JS012611 ', N'JS012611 ', N'JS012611 ', N'JS012611 ', N'0', N'消化', NULL, N'YGMJ20240116-01', N'工程模', NULL, N'2023/2/06', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'2.0905', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216101', N'308', N'202401170044', N'中间翻孔加大', N'干衣机', N'2174433', N'后背板', N'2174433', N'客户量产我司无库存', N'消化', NULL, N'M200063', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.6500', N'1.2656', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216405', N'309', N'202401240044', N'2处凸包移位，1处刺破凸桥移位 ', N'BCD-518', N'2357068', N'B04091404', N'压缩机后罩', N'开模模具设变', N'新开模具无库存', NULL, N'M230209', N'工程模', NULL, N'D+15', N'根据客户要求提供', N'客户', N'0.0000', N'1.9880', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216405', N'310', N'202401240043', N'1处凸包抽芽 折弯 刻印 移位，2处折弯边 移位 ', N'BCD-518', N'2357071', N'B04091405', N'压缩机托板', N'开模模具设变', N'新开模具无库存', NULL, N'M230211', N'连续模', NULL, N'D+15', N'根据客户要求提供', N'客户', N'0.0000', N'4.5765', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216408', N'311', N'202401240047', N'2处冲孔移位', N'智炫 7组', N'23241587 ', N'前板', N'前板', N'新开模具无库存', N'新开模具无库存', NULL, N'M230169', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'1.8306', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216408', N'312', N'202401240039', N'2处折弯边 加料；模具修改2处切边，2处压毛边，2处折弯', N'智炫 9组', N'2341709 ', N'ZB2230703043', N'铰链加强板', N'新开模具无库存', N'新开模具无库存', NULL, N'M230168', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'0.7850', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216441', N'313', N'202401250005', N'设变增加15处刻印', N'导流板', N'2370560', N'IMJ6210020043D2311000004-001', N'导流板落冲模', N'新模未量产无库存', N'新模未量产无库存', NULL, N'M230226', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'1.1300', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216654', N'314', N'202401290055', N'4处冲孔 移位1.0
P2 冲孔修改 修改模板7块；新制零件 12件', N'前板', N'2021703', N'前板\北斗\X04020218\PCM
', N'X04020218', N'0', N'消化', NULL, N'M220001', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'2.3000', N'2.4521', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216654', N'315', N'202401290056', N'4处冲孔 移位1.0
P2 冲孔修改 修改模板7块；新制零件 12件', N'前板', N'2021703', N'前板\北斗\X04020218\PCM
', N'X04020218', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ-20240129-01', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'2.3000', N'2.4521', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'216654', N'316', N'202401290057', N'4处冲孔 移位1.0
P2 冲孔修改 修改模板7块；新制零件 12件', N' 投衣孔300前板', N' X04020316', N'X04020316', N'X04020316', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ-20240129-02', N'工程模Y', NULL, N'D+7', N'根据客户要求提供', N'瑞利杰', N'2.3000', N'2.4521', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'217130', N'317', N'202402020001', N'2处冲孔修改，预计修改模板零件9件，新制零件2件', N'前板', N'0180100806', N'DES01022808/A.001', N'前板', N'新开模具未量产', N'新开模具未量产', NULL, N'M230220', N'工程模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'0.0000', N'0.3955', NULL, N'“0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'217390', N'318', N'202402190008', N'1处缺口修改，预计修改模板8块，新制零件5件', N'558后背板 ', N'2357018', N'IMJ6370020023D2402000008
B09081346', N'后背板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20240219-01', N'连续模', NULL, N'D+20', N'根据客户要求提供', N'客户', N'1.2000', NULL, NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'217507', N'319', N'202402220001', N'5处冲孔取消 2处切边修改
P1修改模板6块，新制零件10件 ；', N'BCD-518', N'2365744', N'B04011832', N'U壳（冲电控盒孔）', N'客户量产我司无库存', N'消化', NULL, N'M230225', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'客户', N'1.3000', N'1.0396', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'219242', N'320', N'202403080017', N'产品九处段曲顶部未拍平，折弯不明显                                                
 P5 工序 新制断曲入块36件 18件可调垫底块，下模折弯块增加压线及R角', N'JC61-06960A', N'JC61-06960A', N'JC61-06960A', N'JC61-06960A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'M210208', N'连续模', NULL, N'D+7', N'根据客户要求提供', N'起和', N'1.8000', N'2.5990', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'219782', N'321', N'202403180031', N'更改原材料，方料改圆料。                                                                   P1：修改模板4件，新制外定位8件，增加订料销。                                                                   P2：修改模板2件，新制外定位8件，新制上模刀口4件，修改下模落料块4件。', N'滚筒后法兰', N'0180100665', N'MJBG057842
DES00805364/A', N'滚筒后法兰', N'-', N'设变前库存消化', NULL, N'M3CB01E2198', N'工程模', NULL, N'D+24', N'根据客户要求提供', N'客户', N'3.1000', N'2.6329', NULL, N'量产处 青岛胶南海尔洗衣机有限公司')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'219782', N'322', N'202403180032', N'更改原材料，方料改圆料。                                                                   P1：修改模板4件，新制外定位8件，增加订料销。                                                                   P2：修改模板3件，新制外定位8件，新制上模刀口4件，修改下模落料块8件。', N'滚筒前法兰', N'0180100664', N'MJBG057851
DES00805363/B', N'滚筒前法兰', N'-', N'设变前库存消化', NULL, N'M3CB01E2197', N'工程模', NULL, N'D+24', N'根据客户要求提供', N'客户', N'2.0300', N'2.7459', NULL, N'量产处 青岛胶南海尔洗衣机有限公司')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'219790', N'323', N'202403180024', N'增加两处抽芽，一处冲孔；                                                                         P2增加3处冲孔；修改模板7件，新制入块10件。堵孔 做镶件                                                 P3增加2处抽芽；修改模板5件，新制入块7件。                                                        P4 P6 P7 增加抽芽让位', N'2T1M3-00002', N'2T1M3-00002', N'Pillar-Right PAR 92', N'2T1M3-00002', N'-', N'设变前库存消化', NULL, N'M220025', N'工程模', NULL, N'24/3/30', N'10', N'瑞利杰', N'0.0000', N'0.3257', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'219790', N'324', N'202403180025', N'      增加3处冲孔，2处抽芽；                                                                         P2增加5处冲孔；修改模板7件，新制入块15件。                                                P3增加2处抽芽；修改模板5件，新制入块8件。                                                       P6 P7 增加抽芽让位                                            ', N'2T1M7-00003', N'2T1M7-00003', N'Pillar-Right PAR 108', N'2T1M7-00003', N'-', N'设变前库存消化', NULL, N'M220027', N'工程模', NULL, N'24/3/30', N'3', N'瑞利杰', N'0.0000', N'0.3157', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'219790', N'325', N'202403180022', N'更改一处冲孔，一处折弯；                                                                         P2修改1处冲孔；修改模板5件，新制入块1件。                                                P7更改折弯；修改折弯冲一件。   ', N'2T1M7-00002', N'2T1M7-00002', N'Pillar-Left PAR 108', N'2T1M7-00002', N'-', N'设变前库存消化', NULL, N'M220026', N'工程模', NULL, N'24/3/30', N'3', N'瑞利杰', N'0.0000', N'0.1128', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'219939', N'326', N'202403210002', N'1. 产品毛刺18处
2. 入块18件 冲头 22件 ', N'JC61-05936A', N'JC61-05936A', N'JC61-05936A', N'JC61-05936A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'17-04-16', N'连续模', NULL, N'S+7', N'0', N'起和', N'1.8500', N'1.5100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'220120', N'327', N'202403250001', N'两处增加缺口，修改模板7件，新制入块10件', N'SC-700WYL/CHP', N'2105353', N'IMJ6370020034D2402000008-001', N'竖向加强铁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20240325-1', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.8000', N'1.4577', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222224', N'328', N'202403260033', N'追加冲孔2处', N'前板', N'0020104692', N'G100568BD12S', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230221', N'工程模', NULL, N'D+25', N'5', N'客户', N'7.0000', N'4.3392', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222345', N'329', N'202403280003', N'左右件共8处内径12.7改为11.7
 预冲孔修改 ，预计 新制零件 32 件；翻边修改 预计新制零件24件；整形 预计新制零件4件
 ', N'66L加强件改模', N'2021680 2021684', N'IMJ6370030051D2401000009-001', N'侧下左/右加强件', N'设变已完成提案', N'消化', NULL, N'19-03-05', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.5000', N'1.7100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222351', N'330', N'202403280009', N' 镀锌板改为彩板', N'43L', N'2118583  1579503', N'2118583  1579503', N'前板', N'0', N'消化', NULL, N'20-08-05', N'工程模', NULL, N'24/4/5', N'20', N'瑞利杰', N'58.0000', N'68.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'331', N'202404030029', N'修理', N'A7976030-PR', N'MOUNTING PLATE', N'A7976030-PR', N'A7976030-PR', N'0', N'消化', NULL, N'15-10-35 ', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'4.2000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'332', N'202404030030', N'修理', N'A7AH1012-PR', N'STAY REAR', N'A7AH1012-PR', N'A7AH1012-PR', N'0', N'消化', NULL, N'YGMJ20240403-01', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'9.3000', N'6.5200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'333', N'202404030028', N'修理', N'A7AH1212-PR', N'RAIL LEFT', N'A7AH1212-PR', N'A7AH1212-PR', N'0', N'消化', NULL, N'14-09-04 ', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'5.5000', N'3.6700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'334', N'202404030031', N'修理', N'A7AH1373-PR', N'TERMINAL', N'A7AH1373-PR', N'A7AH1373-PR', N'0', N'消化', NULL, N'YGMJ20240403-02', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.0000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'335', N'202404030032', N'修理', N'A7AH1375-PR', N'TERMINAL', N'A7AH1375-PR', N'A7AH1375-PR', N'0', N'消化', NULL, N'YGMJ20240403-12', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.1000', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'336', N'202404030033', N'修理', N'A7AH1376-PR', N'TERMINAL', N'A7AH1376-PR', N'A7AH1376-PR', N'0', N'消化', NULL, N'YGMJ20240403-13', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.1000', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'337', N'202404030034', N'修理', N'A7AH1380-PR', N'TERMINAL', N'A7AH1380-PR', N'A7AH1380-PR', N'0', N'消化', NULL, N'YGMJ20240403-14', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.1000', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'338', N'202404030035', N'修理', N'A7AH1634-PR', N'COVER PLATE LOWER', N'A7AH1634-PR', N'A7AH1634-PR', N'0', N'消化', NULL, N'14-09-37', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'12.0000', N'6.8400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'339', N'202404030036', N'修理', N'A7AH2195-PR', N'GROUND CONTACT', N'A7AH2195-PR', N'A7AH2195-PR', N'0', N'消化', NULL, N'YGMJ20240403-03', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.2000', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'340', N'202404030037', N'修理', N'A7AH2636-PR2', N'FIXING PLATE', N'A7AH2636-PR2', N'A7AH2636-PR2', N'0', N'消化', NULL, N'15-11-24', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'2.2000', N'1.2700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'341', N'202404030038', N'修理', N'A7AH5653-PR2', N'PAPER FEED FRAME', N'A7AH5653-PR2', N'A7AH5653-PR2', N'0', N'消化', NULL, N'18-07-08', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'9.0000', N'8.5800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'342', N'202404030039', N'修理', N'A7AH7004-PR', N'CONTACT', N'A7AH7004-PR', N'A7AH7004-PR', N'0', N'消化', NULL, N'YGMJ20240403-04', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.0000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'343', N'202404030040', N'修理', N'A7AH7005-PR', N'CONTACT', N'A7AH7005-PR', N'A7AH7005-PR', N'0', N'消化', NULL, N'YGMJ20240403-05', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.0000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'344', N'202404030041', N'修理', N'A7AH7071-PR', N'CONTACT', N'A7AH7071-PR', N'A7AH7071-PR', N'0', N'消化', NULL, N'YGMJ20240403-06', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.2000', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'345', N'202404030042', N'修理', N'A7AH7072-PR', N'CONTACT', N'A7AH7072-PR', N'A7AH7072-PR', N'0', N'消化', NULL, N'YGMJ20240403-07', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.2000', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'346', N'202404030043', N'修理', N'A7AH7087-PR', N'REINFORCE PLATE', N'A7AH7087-PR', N'A7AH7087-PR', N'0', N'消化', NULL, N'14-10-30', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.4000', N'1.0700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'347', N'202404030044', N'修理', N'A7AH7200-PR', N'FRAME', N'A7AH7200-PR', N'A7AH7200-PR', N'0', N'消化', NULL, N'14-09-15', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'10.0000', N'7.1600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'348', N'202404030045', N'修理', N'IC012611-PR', N'PLATE:GROUND:ADF HINGE:ICARUS', N'IC012611-PR', N'IC012611-PR', N'0', N'消化', NULL, N'16-05-30', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'2.4000', N'1.3500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'349', N'202404030046', N'修理', N'IC012704-PR', N'BKT:RELAY BOARD', N'IC012704-PR', N'IC012704-PR', N'0', N'消化', NULL, N'16-05-31', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'1.6000', N'0.9600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'350', N'202404030047', N'修理', N'ZC304046-PR', N'EARTH PLATE EXIT ROLLER', N'ZC304046-PR', N'ZC304046-PR', N'0', N'消化', NULL, N'YGMJ20240403-08', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'2.4000', N'1.3100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'351', N'202404030048', N'修理', N'A7971310S010-PR', N'BKT:LV', N'A7971310S010-PR', N'A7971310S010-PR', N'0', N'消化', NULL, N'YGMJ20240403-09', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'3.6000', N'2.1200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'352', N'202404030049', N'修理', N'A7AH1327-PR', N'MOUNTING PLATE', N'A7AH1327-PR', N'A7AH1327-PR', N'0', N'消化', NULL, N'YGMJ20240403-10', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'5.3000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222878', N'353', N'202404030050', N'修理', N'A7AH2611S010-PR', N'FRAME LOWER', N'A7AH2611S010-PR', N'A7AH2611S010-PR', N'0', N'消化', NULL, N'YGMJ20240403-11', N'连续模', NULL, N'5月初', N'10', N'瑞利杰', N'22.0000', N'13.9600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'222963', N'354', N'202404090001', N'增加尺寸为30*5.8的方形孔
P2:冲孔修改。模板修改 8块，新制零件 4件
', N'IMJ6370020008D2402000004-001', N'2172102', N'HSPDW-H-T-0098
X04010443', N'干衣机侧板改', N'客户量产我司无库存', N'消化', NULL, N'YGMJ20240409-01', N'工程模', NULL, N'D+7', N'10', N'客户', N'1.2000', N'1.2091', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'223138', N'355', N'202404110060', N'1处凸包加宽1.0，加深0.5 ，增加15度折弯成型1处
P1 凸包加大1处 预计修改模板4块，新制零件1件； 
P2 凸包让位加大，预计修改模板1块， ；
P3~P4 凸包位置增加避让，下模加仿形，预计修改模板5块，新制零件4件；
P5 脱板压15度 并压平成型，预计修改模板5块，新制零件20件；
 ', N'BCD-518', N'2357068', N'B04091404', N'压缩机后罩', N'客户量产我司无库存', N'消化', NULL, N'M230209', N'工程模', NULL, N'D+20', N'10', N'客户', N'3.7000', N'3.1979', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'224104', N'356', N'202404270013', N'6处孔位修改，4处圆孔移动1mm，2处挂柱孔长度加长1mm', N'前板', N'0020104692', N'G100568BD12S', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230221', N'工程模', NULL, N'D+4', N'0', N'客户', N'0.0000', N'1.0735', NULL, N'"0"代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'224107', N'357', N'202404270017', N'连续模具工艺更改，5步工作工序 工艺变更', N'H7D03764A ', N'H7D03764A ', N'吊钩', N'吊钩', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240059', N'连续模', NULL, N'D+7', N'3', N'利浩', N'0.0000', N'2.0679', NULL, N'“0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'224108', N'358', N'202404270015', N'连续模具工艺更改，5步工作工序 工艺变更', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230094', N'连续模', NULL, N'D+7', N'3', N'客户', N'0.0000', N'2.0679', NULL, N'“0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'224334', N'359', N'202404250069', N'产品毛刺，客户邀请新制刀口冲子和入子', N'JC61-04003A', N'JC61-04003A', N'JC61-04003A', N'JC61-04003A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'M220023', N'连续模', NULL, N'D+7', N'0', N'起和', N'1.2000', N'0.5336', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'225386', N'360', N'202405240011', N'产品增加2处缺口', N'XYJ-1124051', N'0020104803', N'M21124E7250A~E', N'外壳后U型', N'0', N'0', NULL, N'M240106', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.0600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'225468', N'361', N'202405250034', N'新制 夹板 脱板 下模板', N'前板', N'0020104692', N'G100568BD12S', N'前板', N'0', N'0', NULL, N'M230221', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.2750', NULL, N'“0”代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'226734', N'362', N'202405300055', N'产品毛刺 修理', N'JC70-00539A', N'JC70-00539A', N'JC70-00539A', N'JC70-00539A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'19-07-28', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.8000', N'0.5400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'228380', N'363', N'202406130015', N'中间翻孔加大0.1', N'轴承座', N'2347599 2279621X04030561', N'轴承座', N'轴承座', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M220087', N'工程模', NULL, N'D+7', N'20', N'待定', N'0.6000', N'0.4294', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'228393', N'364', N'202406130021', N'改模不进行，只收取费用', N'JC70-00539A ', N'JC70-00539A ', N'JC70-00539A ', N'JC70-00539A ', N'0', N'0', NULL, N'YGMJ20240613', N'连续模', NULL, N'0', N'0', N'客户', N'0.5000', N'0.0000', N'0.5000', N'改模不进行，只收取费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'228489', N'365', N'202406140014', N'U壳  增加模高', N'U形壳体', N'0120103382', N'PZF560HGWBB', N'U形壳体', N'客户量产', N'客户量产我司无库存', NULL, N'M230206', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.7900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'228727', N'366', NULL, NULL, N'面板组件', N'0044011740~42', N'TS-BUC-1LEII 0.5W--B008W-B009W-BF002W', N'面板组件', N'0', N'消化', NULL, NULL, N'连续模', NULL, N'D+7', N'0', N'瑞利杰', NULL, N'10.8000', NULL, N'"0" 代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'229500', N'367', N'202407040008', N'2341605增加2处冲孔，增加2处翻孔，局部型面更改2341604增加2处翻孔，局部型面更改', N'智炫 9组', N'23416042341605', N'ZB2230703029
ZB2230703030', N'加强件左下/右下', N'0', N'设变前库存正常消化', NULL, N'M230167', N'连续模', NULL, N'2024/7/13', N'20', N'客户', N'4.0000', N'3.1979', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'229774', N'368', N'202407090016', N'无设变只收取费用', N'X04020107', N'X04020107', N'X04020107
IMJ6370020008D2309000014-001', N'后盖板', N'0', N'客户量产我司无库存', NULL, N'YGMJ20240709-01', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.0900', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231344', N'369', N'202407200079', N'设变内容：产品切边形象更改
M240134：连续模连料点更改，连续模更改前面切边5步，做快拆快换，最后一步切断出料更改1步，最后1步新增浮料块更改出料方式。', N'1323929', N'1323929', N'RSAG8.038.9987\中性\ROH', N'金属支架', N'0', N'设变前正常生产
设变后派生物料号1324372', NULL, N'M240134', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'3.5000', N'4.1810', NULL, N'派生物料号：1324372')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231605', N'370', N'202407250025', N'在平面冲孔处增加一处凸包', N'北美818项目', N'2405413', N'B04041538', N'箱底顶板', N'新模未量产', N'新模未量产', NULL, N'M240129', N'工程模', NULL, N'D+7', N'20', N'客户', N'2.0000', N'1.7854', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231625', N'371', N'202407250136', N'新做一个镶块', N'JC61-04503A', N'JC61-04503A', N'JC61-04503A', N'JC61-04503A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'YGMJ20240725-1', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.3000', N'0.3616', NULL, N'
客户业务费500')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231625', N'372', N'202407250137', N'产品毛刺', N'JC61-06740A ', N'JC61-06740A ', N'JC61-06740A ', N'JC61-06740A ', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'YGMJ20240725-2', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.4400', N'0.3400', NULL, N'客户业务费1400')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231700', N'373', N'202407260009', N'2处翻边孔由12.7改为11.7', N'箱体', N'1913538', N'X04010190
X04010191', N'1913538', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20240726-01', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.2000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231700', N'374', N'202407260010', N'2处翻边孔由12.7改为11.7', N'箱体', N'2145433', N'X04010429
X04010430
', N'2145433', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20240726-02', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.2000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231700', N'375', N'202407260011', N'2处翻边孔由12.7改为11.7', N'箱体', N'2031422', N'X04010388
X04010389
', N'2031422', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20240726-03', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.2000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'231950', N'376', N'202408010006', N'连续模具工艺更改，5步工作工序 工艺变更', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'H7D03764A', N' 客户量产我司无库存', N'
客户量产我司无库存
', NULL, N'M230093', N'连续模', NULL, N'D+7', N'3', N'客户', N'0.0000', N'2.0679', NULL, N'"0"代表免费 ')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'232018', N'377', N'202408020035', N'1321152派生1320811', N'VL7N', N'1321152', N'RSAG8.038.9887钣金散热小板 ', N'钣金散热小板 ', N'正常生产', N'消化', NULL, N'M240008', N'连续模', NULL, N'D+7', N'20', N'瑞利杰', N'1.0000', N'0.4500', NULL, N'派生后物料号1320811


外协改模 报价0.45万')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'232286', N'378', N'202408070028', N'前板叠边取消', N'前板', N'0180100823', N'2023121168622
DES01114822/A.001
CGY 12L8TU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230308', N'工程模', NULL, N'D+21', N'30', N'客户', N'3.6000', N'1.5538', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'233304', N'379', N'202408270005', N'切边增加5mm', N'MJ-24023-2024年备份模第一批', N'H7D04528A', N'H7D04528A', N'水泵支架', N'0', N'0', NULL, N'M240041', N'连续模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'1.6837', NULL, N'“0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'233577', N'380', N'202408310032', N'方孔处新增快换结构', N'0160100024', N'0160100024', N'M21124E7166A~F', N'主控板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240092', N'工程模', NULL, N'D+20', N'4', N'客户', N'4.7000', N'5.3110', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'233646', N'381', N'202409020118', N'箱体各增加8处冲孔，6处转角翻边处加高1mm，做到含料厚3.5-4.0高度', N'0020101850', N'0020101850', N'MJBG063174
DES01123520/B
NGFL28-34', N'外壳后U型1', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240004', N'工程模', NULL, N'D+29', N'0', N'客户', N'3.0000', N'4.0228', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'233646', N'382', N'202409020120', N'箱体各增加8处冲孔，6处转角翻边处加高1mm，做到含料厚3.5-4.0高度', N'0020103734', N'0020103734', N'MJBG063178
D00037336/B
PFQ89HSSV0WW', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240003', N'工程模', NULL, N'D+29', N'0', N'客户', N'3.0000', N'4.0228', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'233646', N'383', N'202409020121', N'箱体各增加8处冲孔，6处转角翻边处加高1mm，做到含料厚3.5-4.0高度', N'0020101863', N'0020101863', N'MJBG063168
DES01123572/B
NGFL28-32', N'外壳后U型2', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240005', N'工程模', NULL, N'D+29', N'0', N'客户', N'3.0000', N'4.0228', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'233724', N'384', N'202409040001', N'箱体1处增加压筋和折弯边', N'XYJ-1124051', N'0020104803', N'M21124E7250A~E', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240106', N'工程模', NULL, N'D+31', N'0', N'客户', N'10.3000', N'10.7237', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'234257', N'385', N'202409130027', N'1.追加一处压型冲孔。  2.4序新增上下托板匹配冲床设备（1600*1200*30共8块）', N'U形壳体', N'0120103382', N'PZF560HGWBB', N'U形壳体', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230206', N'工程模', NULL, N'D+28', N'0', N'客户', N'9.2000', N'7.7179', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'234797', N'386', N'202409230057', N'折弯冲头崩裂，新制1件折弯冲头
', N'JC61-06807A', N'JC61-06807A', N'JC61-06807A', N'JC61-06807A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'M220006', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.2200', N'0.1944', NULL, N'客户业务费800元')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'234797', N'387', N'202409230058', N'模板裂修理', N'JC61-05936A
', N'JC61-05936A', N'JC61-05936A', N'JC61-05936A', N'起和量产我司无库存', N'起和量产我司无库存', NULL, N'17-04-16', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.7000', N'0.5200', NULL, N'客户业务费500元')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'234935', N'388', N'202409260051', N'追加2处直径9mm圆冲孔', N'前板', N'2352393 ', N'前板', N'前板', N'0', N'消化', NULL, N'M230191', N'工程模', NULL, N'D+7', N'10', N'客户', N'0.9000', N'1.5000', NULL, N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'235660', N'389', N'202410110036', N'设变内容：见右图
改模方案:将快换涉及的所有冲孔在P2实现，将快换涉及的所有抽孔和压印在P3实现，P4新做滑块，增加避位', N'干衣机', N'2174433', N'后背板', N'2174433', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M200063', N'工程模', NULL, N'D+7', N'20', N'客户', N'4.7000', N'4.3844', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'235660', N'390', N'202410110037', N'设变内容：取消1处方孔，增加3处冲孔
连续模：翻修模板8块，新制镶件6块，新制冲头3件', N'智炫 9组', N'2341603', N'ZB2230703027
ZB2230703028', N'加强件左上 /右上', N'0', N'已改', NULL, N'M230166', N'连续模', NULL, N'D+7', N'20', N'客户', N'2.0000', N'1.1074', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'235912', N'391', N'202410160018', N'设变内容：型面更改3处，冲孔增加4处，抽孔增加2处，更改冲孔1处，凸点增加2处
P1拉伸模：上模翻铣型面，下模板翻割，新加入子4件，下模板翻修螺丝孔，下模座翻修螺丝孔
P2冲孔模：上模座翻修止付螺丝孔，上夹板翻割，新加夹板入子3件，止挡板翻铣冲头过孔，上脱板翻割、翻铣避位，新加上脱板入子1件，下模板翻割，新加下模板入子5件。下垫板下模座翻修落料孔
P3翻孔模：上模座翻修止付螺丝孔，上夹板翻割冲头孔，止挡板翻修冲头过孔，脱料板翻割，新加脱板入子2件，下模板翻修，新加入子4件，下垫板，下模座翻修顶针孔
P4折弯模：冲头翻铣，下模板翻割新加入子。', N'后板', N'0180100825', N'MJBG064554', N'后板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230311', N'工程模', NULL, N'D+35', N'0', N'客户', N'3.3000', N'3.1301', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'235912', N'392', N'202410160019', N'设变内容：设变，型面更改
P1拉伸模：上模板翻修新加入块，压料板翻修新加入块，拉伸公翻修加入子。
P2落冲模：下模复合公翻割新加镶件，脱料板翻割新加镶件，母模板翻修新加入子
P3拍毛刺冲孔模：上模翻修模板，上模新加拍毛刺入子，下模翻修模板，下模新加拍毛刺入子，冲孔移位', N'底板盖板', N'0020104736', N'MJBG063731', N'底板盖板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230310', N'工程模', NULL, N'D+25', N'0', N'客户', N'3.0000', N'3.2770', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'236067', N'393', N'202410180028', N'取消1处方孔，增加3处冲孔', N'智炫 9组', N'23416022341603', N'ZB2230703027
ZB2230703028', N'加强件左上 /右上', N'0', N'消化', NULL, N'M230166', N'连续模', NULL, N'D+7', N'20', N'客户', N'2.0000', N'1.1074', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'236284', N'394', N'202410210018', N'产品一处切边减小0.8mm', N'VL7N新品招标', N'1320959', N'金属支架\RSAG8.038.8214\中性\ROH\X1
', N'金属支架', N'0', N'消化', NULL, N'M230241', N'工程模', NULL, N'D+7', N'10', N'瑞利杰', N'0.9500', N'0.3000', NULL, N'外协传智改模成本外协报价')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'236284', N'395', N'202410210019', N'产品一处切边减小0.5mm', N'1321466', N'1321466', N'RSAG8.038.9897', N'金属支架', N'0', N'消化', NULL, N'M240006', N'连续模', NULL, N'D+7', N'10', N'瑞利杰', N'1.0500', N'0.4800', NULL, N'外协阿特森改模
成本外协报价')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'236393', N'396', N'202410230004', N'每个加强件增加5处孔位，冲孔模内共增加10处冲孔', N'加强件左下、右下', N'2031422', N'X04010388
IMJ6370020008D2409000011-001', N'加强件左下、右下', N'0', N'客户量产我司无库存', NULL, N'YGMJ20241023-01', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.2000', N'1.2091', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'236393', N'397', N'202410230005', N'增加2处冲孔', N'前下加强件', N'2145435', N'X04010431
IMJ6370020008D2409000011-002', N'前下加强件', N'0', N'客户量产我司无库存', NULL, N'YGMJ20241023-02', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.9000', N'0.9153', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'236909', N'398', N'202410300031', N'派生一个新机种，4处铆钉位置变动，并缩短铆钉。派生新机种物料号1325128  RSAG8.038.10055', N'VL7N新品招标', N'13205171320661', N'金属支架\RSAG8.038.9828\中
性\ROH
金属支架\RSAG8.038.9843\中
', N'金属支架', N'0', N'消化', NULL, N'M230243', N'工程模', NULL, N'D+7', N'10', N'瑞利杰', N'1.0000', N'1.1978', NULL, N'派生后物料1325128')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'237085', N'399', N'202411010039', N'1.刀口更改6处（产品加料）', N'XWJ-1124014GEA', N'0120103913', N'MY1124E7746A~E', N'装饰罩', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240152', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'237109', N'400', N'202411020003', N'增加1处冲孔，3处翻孔移位3mm', N'XYJ-1124051', N'0020104803', N'M21124E7250A~E', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240106', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'1.8930', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'238808', N'401', N'202411130067', N'改模内容：海尔模具匹配A2线生产改模评估报价  0180100145前板
P1:增加上垫脚，增加上托板
P2：上模翻铣架模槽，下模增加氮气弹簧，增加下垫脚，增加下托板
P3：增加上垫脚，增加上托板
P4：增加上垫脚，增加上托板
P5：增加上垫脚，增加上托板
P6：增加上垫脚，增加上托板
P7：增加上垫脚，增加上托板
P8：增加上垫脚，增加上托板', N'0180100145', N'0180100145', N'前板', N'前板', N'0', N'刚移模未生产', NULL, N'YGMJ20241113', N'工程模', NULL, N'D+15', N'0', N'瑞利杰', N'0.0000', N'6.0455', NULL, N'免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'238968', N'402', N'202411160006', N'定位孔1、螺钉孔2、斜面3整体往上移动2mm；过孔4整体网上移动0.6mm；钣金支架左右特征镜像；', N'55R7K', N'1313342', N'金属支架\RSAG8.038.9676\中性\ROH
', N'金属支架', N'0', N'消化', NULL, N'M230128', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'2.9400', N'2.9400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'239148', N'403', N'202411200028', N'左右墙板为我司开的下料模具，为适用客户处折弯模具的共用，需改模客户处第三序第四序模具的定位来匹配我司下料模料片的尺寸', N'2434473', N'2434473', N'L04052122', N'左侧加强板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240209', N'连续模', NULL, N'D+3', N'20', N'客户', N'1.5000', N'1.3210', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'239288', N'404', N'202411210052', N'产品加料，增加1处冲孔', N'7S热泵干衣机连接板', N'23420272342028', N'连接板', N'7S热泵干衣机连接板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230173', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.1000', N'0.8814', NULL, N'P1/P2改模')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'239510', N'405', N'202411250066', N'P1 上下模加工型面 P2型面加工避位，增加冲头整型。 P3 P4 P5加工型面避位', N'XYJ-1124051', N'0020104803', N'M21124E7250A~E', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240106', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'2.3956', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'239759', N'406', N'202411270093', N'整体型面更改', N'XYJ-1124065', N'0160100016', N'M31124E7348A~D', N'侧板右', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240112', N'工程模', NULL, N'D+55', N'0', N'客户', N'9.5000', N'11.9215', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'239759', N'407', N'202411270094', N'整体型面更改', N'XYJ-1124065', N'0160100015', N'M31124E7349A~C', N'侧板左', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240113', N'工程模', NULL, N'D+55', N'0', N'客户', N'9.0000', N'11.4695', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'240007', N'408', N'202411300040', N'产品型面更改，翻孔增加20个（目前项目进度已绘图完成  钢料已买，冲头已经定制，五金件已采购，加工环节没启动）', N'内桶料片', N'0030104026', N'DES01448336/A.001
XQB100-BZ23D', N'内桶料片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240235', N'工程模', NULL, N'0', N'0', N'客户', N'3.0000', N'0.8136', NULL, N'"0"代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'240270', N'409', N'202412030049', N'镶件 入块磨损造成毛刺', N'JC63-05785A', N'JC63-05785A', N'JC63-05785A', N'JC63-05785A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'17-08-12', N'连续模', NULL, N'D+7', N'0', N'客户', N'0.5800', N'0.4739', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'242089', N'410', N'202412110028', N'·1、几乎所有裁切、冲孔刀口磨损严重，导致冲切不畅，大量掉渣、划伤，废渣四处飞散，冲压生产中造成大量压伤、鼓包。
 2、多次模板开裂，造成裁切不断，产品尺寸超差，把手口位置把手安装不牢就是这个原因。
 3、模具固有缺陷，折弯成型入块冲头没有做良好的表面处理（TD处理），致使产品折弯时磨损掉渣，又造成大量压伤、鼓包。', N'0030101935', N'0030101935', N'0030101935', N'箱体', N'0', N'消化', NULL, N'YGMJ20241211', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'3.5500', N'3.5821', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'243032', N'411', N'202412210066', N'取消卡扣', N'NM25112405 MX4 stand', N'NM25112405 MX4 stand', N'NM25112405 MX4 stand', N'NM25112405 MX4 stand', N'0', N'消化', NULL, N'4096-2053塑料件', N'塑料件', NULL, N'D+1', N'0', N'瑞利杰', N'0.0000', N'0.4000', NULL, N'免费 
（成本外协评估）')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'243722', N'412', N'202412260126', N'增加1处U形缺口', N'1322858', N'1322858', N'RSAG8.038.9956', N'金属支架', N'0', N'设变前库存消化', NULL, N'M240084', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'0.4500', N'0.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'243722', N'413', N'202412260127', N'外形缺口更改', N'1322865', N'1322865', N'RSAG8.038.9960', N'金属支架', N'0', N'设变前库存消化', NULL, N'M240086', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'0.6000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'243843', N'414', N'202412280169', N'2处切边更改，4处冲孔加大，8处冲孔增加', N'0180100869', N'0180100869', N'CGS12YTGBLCU1
DES01323413/A.002', N'侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240174', N'工程模', NULL, N'D+15', N'0', N'客户', N'4.6000', N'3.9600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244247', N'415', N'202412310037', N'1处切边缺口加大', N'前板', N'2352393 ', N'前板', N'前板', N'0', N'消化', NULL, N'M230191', N'工程模', NULL, N'D+15', N'20', N'客户', N'1.5000', N'1.2882', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244281', N'416', N'202412310121', N'产品5处切边更改，一处型面更改', N'2433667', N'2433667', N'KJW0100194', N'端板-大', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240206', N'连续模', NULL, N'D+7', N'20', N'客户', N'1.2000', N'1.1526', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244507', N'417', N'202501030038', N'上模板断裂', N'5QJ90-00039', N'5QJ90-00039', N'5QJ90-00039', N'5QJ90-00039', N'客户量产我司无库存', N'
客户量产我司无库存
', NULL, N'20-06-14', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.9000', N'0.4200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244715', N'418', N'202501060070', N'新制 P2', N'前板', N'2021703', N'前板\北斗\X04020218\PCM
', N'X04020218', N'0', N'消化', NULL, N'M220001', N'工程模', NULL, N'D+15', N'0', N'瑞利杰', N'25.0000', N'19.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244722', N'419', N'202501060075', N'新制 P2', N'干衣机', N'2172118', N'内筒后盖', N'2172118', N'0', N'消化', NULL, N'M200065', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'12.2000', NULL, N'免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244794', N'420', N'202501060124', N'1、增加3处冲孔，1处抽芽
2、翻边高度加高2.5mm', N'0020104803', N'0020104803', N'M21124E7250A~E', N'外壳后U型', N'客户设变我司无库存', N'设变我司无库存', NULL, N'M240106', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'2.1240', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244794', N'421', N'202501060125', N'1增加3处冲孔，1处抽芽
2、翻边高度加高2.5mm', N'0020104803', N'0020104803', N'DES01499455/A
彩板箱体', N'外壳后U型', N'客户设变我司无库存', N'设变我司无库存', NULL, N'M240271', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'1.6724', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244794', N'422', N'202501060128', N'增加3处冲孔，1处1增加3处冲孔，1处抽芽
2、翻边高度加高2.5mm', N'0020104803', N'0020104803', N'DES01543190/A
彩板箱体', N'外壳后U型+后背盖板', N'客户设变我司无库存', N'客户设变我司无库存', NULL, N'M240312', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'1.6724', NULL, N'“0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'244794', N'423', N'202501060129', N'1增加3处冲孔，1处抽芽
2、翻边高度加高2.5mm', N'0020104803', N'0020104803', N'DES01543205/A
彩板箱体', N'外壳后U型+后背盖板', N'客户设变我司无库存', N'客户设变我司无库存', NULL, N'M240310', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'1.6724', NULL, N'“0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245084', N'424', N'202501090007', N'形象变形改善
（详见图片）', N'GAMORA', N'5B227-40321', N'PLATE LSU SIDE', N'5B227-40321', N'新品未量产无库存', N'新品未量产无库存', NULL, N'M230283', N'工程模', NULL, N'2025/01/17', N'10', N'新兴', N'0.0000', N'0.0000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245319', N'425', N'202501110005', N'Φ4.1 hole 추가
공차 및 위치는 도면 참조할 것
', N'JC61-04439A', N'JC61-04439A', N'BRACKET-GEAR', N'JC61-04439A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'18-03-43', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.7250', N'0.5950', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245319', N'426', N'202501110004', N'1、''M''각인 추가
2、Φ4 hole 추가
공차 및 위치는 도면 참조할 것

', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEFT', N'JC61-08567A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210216', N'工程模', NULL, N'D+7', N'0', N'起和', N'0.7250', N'0.5950', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245319', N'427', N'202501110006', N'1、Φ4.1 hole 추가
공차 및 위치는 도면 참조할 것
2、Φ10 hole 추가
공차 및 위치는 도면 참조할 것
', N'JC61-08563A', N'JC61-08563A', N'BRACKET DRIVE-MAIN', N'JC61-08563A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210217', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.9425', N'0.7600', NULL, N'"')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245319', N'430', N'202501130073', N'1、''M''각인 추가
2、Φ4 hole 추가
공차 및 위치는 도면 참조할 것

', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEET', N'JC61-08567A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210185', N'工程模', NULL, N'D+7', N'0', N'起和', N'0.7250', N'0.5950', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245319', N'431', N'202501130074', N'1、Φ4.1 hole 추가
공차 및 위치는 도면 참조할 것
2、Φ10 hole 추가
공차 및 위치는 도면 참조할 것
', N'JC61-08563A', N'JC61-08563A', N'
BRACKET DRIVE-MAIN', N'JC61-08563A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210186', N'连续模', NULL, N'D+7', N'0', N'起和', N'0.9425', N'0.7600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245497', N'432', N'202501130097', N'H7C14758B 增加2处一字型刻印线 ', N'H7C14758B', N'H7C14758B', N'H7C14758B', N'H7C14758B', N'0', N'消化', NULL, N'YGMJ20250113-01', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1330', N'0.3842', NULL, N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245497', N'433', N'202501130098', N'H7C14758C 增加2处一字型刻印线 ', N'H7C14758C', N'H7C14758C', N'H7C14758C', N'H7C14758C', N'0', N'消化', NULL, N'1 YGMJ20250113-02', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1330', N'0.3842', NULL, N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245497', N'434', N'202501130099', N'H7C14759B 增加2处一字型刻印线 ', N'H7C14759B', N'H7C14759B', N'H7C14759B', N'H7C14759B', N'0', N'消化', NULL, N'1 YGMJ20250113-03', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1330', N'0.3842', NULL, N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245497', N'435', N'202501130100', N'H7C14759C 增加2处一字型刻印线 ', N'H7C14759C', N'H7C14759C', N'H7C14759C', N'H7C14759C', N'0', N'消化', NULL, N'1 YGMJ20250113-04', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1330', N'0.3842', NULL, N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245497', N'436', N'202501130101', N'H7C14760B 增加2处一字型刻印线 ', N'H7C14760B', N'H7C14760B', N'H7C14760B', N'H7C14760B', N'0', N'消化', NULL, N'1 YGMJ20250113-05', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1340', N'0.3842', NULL, N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'245497', N'437', N'202501130102', N'H7C14760C 增加2处一字型刻印线 ', N'H7C14760C', N'H7C14760C', N'H7C14760C', N'H7C14760C', N'0', N'消化', NULL, N'1 YGMJ20250113-06', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1340', N'0.3842', NULL, N'"0" 代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'246453', N'438', N'202501210096', N'   产品孔位与切口5处更改', N'门壳', N'0120104017', N'DES01371702/A.001
CH 3E7F0S', N'门壳', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240197', N'工程模', NULL, N'D+20', N'0', N'客户', N'0.0000', N'3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'247793', N'439', N'202502110066', N'将后背盖板处箱体翻边角度
更改至45度', N'0020101863', N'0020101863', N'2023121869556
ES01123572/A.001
CE0HU6E0H', N'外壳后U型2', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240005', N'工程模', NULL, N'D+40', N'0', N'客户', N'8.5000', N'5.4200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'247793', N'440', N'202502110065', N'将后背盖板处箱体翻边角度
更改至45度', N'0020101850', N'0020101850', N'2023121869556
DES01123520/A.001
CE0HU6E0H', N'外壳后U型1', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240004', N'工程模', NULL, N'D+40', N'0', N'客户', N'8.5000', N'5.4200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'247793', N'441', N'202502110067', N'将后背盖板处箱体翻边角度
更改至45度', N'0020103734', N'0020103734', N'2023122069658
D00037336/A.001
CE0HU6E0H', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240003', N'工程模', NULL, N'D+40', N'0', N'客户', N'8.5000', N'5.4200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'247978', N'442', N'202502130013', N'1327086基于1321466派生后壳钣金支架（2处冲凸特征取消，改为平面）', N'1321466', N'1327086', N'RSAG8.038.9897', N'金属支架', N'0', N'消化', NULL, N'M240006', N'连续模', NULL, N'D+7', N'20', N'瑞利杰', N'0.7500', N'0.8362', NULL, N'改模后派生物料号1327086，原物料号1321466')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248001', N'443', N'202502130022', N'在1235063模具上新增机种1414390.取消1处凸包。2.取消一个圆形小凸包，增加一个圆形大凸包。3.取消1处抽孔，2处冲孔。4.2处料边更改。5.取消1处凸点', N'1235063', N'1414390', N'金属支架RSAG8.038.7731中性ROH', N'金属支架', N'0', N'消化', NULL, N'20-01-31', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'8.2700', N'8.6897', NULL, N'派生品
原物料号：1235063')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248001', N'444', N'202502130018', N'413645底座连接支架派生2个机种', N'1413645', N'1416007', N'底座连接支架\RSAG8.038.53437\ROH', N'底座连接支架', N'0', N'消化', NULL, N'M250011', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'1.4100', N'0.8814', NULL, N'派生品
原物料号：1413645')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248001', N'445', N'202502130019', N'改模+新制P1-P4', N'1322855', N'1326944', N'RSAG8.038.9955', N'金属支架', N'0', N'消化', NULL, N'M240083', N'工程模', NULL, N'D+25', N'20', N'瑞利杰', N'13.6000', N'11.1000', NULL, N'派生品
原物料号：1322855')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248001', N'446', N'202502130020', N'改模+新制P1', N'1322866', N'1327063', N'RSAG8.038.9961', N'金属支架', N'0', N'消化', NULL, N'M240087', N'工程模', NULL, N'D+25', N'20', N'瑞利杰', N'1.2000', N'1.4000', NULL, N'派生品
原物料号：322866')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248102', N'447', N'202502140033', N'1、凸包加大，一处冲孔移位，新增2处凸点
2、1处翻孔移动', N'北美818项目', N'2405413', N'B04041538', N'箱底顶板', N'0', N'消化', NULL, N'M240129', N'工程模', NULL, N'D+7', N'0', N'客户', N'4.0000', N'3.6612', NULL, N'24.8.22和24.9.30日两次设变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248449', N'448', N'202502170010', N'切边处补料', N'致炫I5', N'2373348', N'IMJ6370020008D2311000015-001', N'前板', N'0', N'消化', NULL, N'M230238', N'工程模', NULL, N'D+7', N'20', N'客户', N'0.8500', N'0.5410', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248638', N'449', N'202502200030', N'4处型面更改，3处冲孔更改，1处切边更改', N'XYJGZ-1125042', N'00201050380020105039', N'DES01502665/B
XQGL120-BLDV696SU1', N'外壳左右侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240269', N'工程模', NULL, N'D+21', N'0', N'客户', N'4.7000', N'3.4183', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'248747', N'450', N'202502210019', N'2处门锁孔微调，4处锥形凸包缩小', N'XYJGZ-1125045', N'0020105020', N'DES01512457/B
XQGL120-BLDV696SU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240270', N'工程模', NULL, N'D+21', N'105', N'客户', N'2.9000', N'2.2261', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'249063', N'451', N'202502240064', N'新增5处冲孔', N'XYJ-1124235', N'0180100908', N'DES01520821/A.001
CG S12BYTUTWGU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240292', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'2.8589', NULL, N'此改模免费事由减免M240279 首试拖期通报 罚款合同金额3%。（详见附件罚款单）')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'249275', N'452', N'202502260003', N'1、''M''각인 추가
2、Φ4 hole 추가
공차 및 위치는 도면 참조할 것

', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEET', N'JC61-08567A', N'0', N'0', NULL, N'M240191', N'连续模', NULL, N'D+7', N'5', N'瑞利杰', N'0.0000', N'0.0000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'249477', N'453', N'202502280023', N'2处型面更改', N'00201050270020105028', N'00201050270020105028', N'DES01476628/A.001
DES01476627/A.001', N'外壳左侧板+外壳右侧板1 2', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240261', N'工程模', NULL, N'D+21', N'95', N'客户', N'3.0000', N'1.6900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'249477', N'455', N'202502280026', N'新增1处翻孔特征', N'0020105025', N'0020105025', N'DES01490694/A.001', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240263', N'工程模', NULL, N'D+15', N'0', N'客户', N'1.8500', N'2.2148', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'249928', N'456', N'202503050003', N'2处转角处加料，增加1处长折边及长折边上冲孔，取消5处冲方孔，2处减少料边，加大避让', N'XYJGZ-1125071', N'0020105026', N'DES01476609/C
H1210-MBLNE/QT98TU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240260', N'工程模', NULL, N'D+35', N'125', N'客户', N'7.0000', N'6.4620', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250100', N'457', N'202503070003', N'1处冲孔加大', N'原物料号1409745', N'1415418', N'RSAG8.038.52808', N'底座连接支架', N'0', N'消化', NULL, N'M240194', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'0.5800', N'0.7006', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'458', N'202503070028', N'修理模具', N'A7971000S010-PR', N'A7971000S010-PR', N'GUIDE:FRONT:TRASFER', N'A7971000S010-PR', N'0', N'消化', NULL, N'YGMJ20250307-01', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'3.0000', N'0.8500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'459', N'202503070029', N'修理模具', N'A7977721S010-PR', N'A7977721S010-PR', N'FRAME / F', N'A7977721S010-PR', N'0', N'消化', NULL, N'YGMJ20250307-02', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'1.7000', N'0.4800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'460', N'202503070030', N'修理模具', N'A7977722S010-PR', N'A7977722S010-PR', N'FRAME / R', N'A7977722S010-PR', N'0', N'消化', NULL, N'YGMJ20250307-03', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'4.2000', N'1.1800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'461', N'202503070031', N'修理模具', N'A7AH1000-PR', N'A7AH1000-PR', N'FRAME', N'A7AH1000-PR', N'0', N'消化', NULL, N'YGMJ20250307-04', N'工程模', NULL, N'3月末', N'10', N'瑞利杰', N'23.0000', N'6.9700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'462', N'202503070032', N'修理模具', N'A7AH1001-PR', N'A7AH1001-PR', N'FRAME', N'A7AH1001-PR', N'0', N'消化', NULL, N'YGMJ20250307-05', N'工程模', NULL, N'3月末', N'10', N'瑞利杰', N'13.6000', N'3.8300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'463', N'202503070033', N'修理模具', N'A7AH1010-PR', N'A7AH1010-PR', N'BASE FRAME', N'A7AH1010-PR', N'0', N'消化', NULL, N'''14-09-35', N'工程模', NULL, N'3月末', N'10', N'瑞利杰', N'9.5000', N'3.3100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'464', N'202503070035', N'修理模具', N'A7AH1011-PR', N'A7AH1011-PR', N'REINFORCE PLATE', N'A7AH1011-PR', N'0', N'消化', NULL, N'YGMJ20250307-06', N'工程模', NULL, N'3月末', N'10', N'瑞利杰', N'9.6000', N'3.5300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'465', N'202503070036', N'修理模具', N'A7AH1211-PR', N'A7AH1211-PR', N'RAIL LEFT', N'A7AH1211-PR', N'0', N'消化', NULL, N'''14-09-03', N'工程模', NULL, N'3月末', N'10', N'瑞利杰', N'4.2000', N'1.3400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'466', N'202503070037', N'修理模具', N'A7AH1310-PR', N'A7AH1310-PR', N'BRACKET:HDD', N'A7AH1310-PR', N'0', N'消化', NULL, N'''17-02-04', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'3.6000', N'1.1100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'467', N'202503070038', N'修理模具', N'A7AH1323-PR', N'A7AH1323-PR', N'MOUNTING PLATE', N'A7AH1323-PR', N'0', N'消化', NULL, N'''14-10-34', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'1.8000', N'0.5200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'468', N'202503070039', N'修理模具', N'A7AH4062-PR', N'A7AH4062-PR', N'FIXING PLATE', N'A7AH4062-PR', N'0', N'消化', NULL, N'''14-09-11', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'2.0000', N'0.5500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'469', N'202503070040', N'修理模具', N'A7AH5653-PR', N'A7AH5653-PR', N'PAPER FEED FRAME', N'A7AH5653-PR', N'0', N'消化', NULL, N'''18-07-0', N'工程模', NULL, N'3月末', N'10', N'瑞利杰', N'4.6000', N'1.7500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'470', N'202503070041', N'修理模具', N'A7AH5660-PR', N'A7AH5660-PR', N'REINFORCE PLATE', N'A7AH5660-PR', N'0', N'消化', NULL, N'14-10-32', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'2.0000', N'0.5800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'471', N'202503070042', N'修理模具', N'A7AH6043-PR2', N'A7AH6043-PR2', N'COVER', N'A7AH6043-PR2', N'0', N'消化', NULL, N'''18-07-09', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'1.7500', N'0.4900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'472', N'202503070043', N'修理模具', N'A7AH6226-PR2', N'A7AH6226-PR2', N'MOUNTING PLATE', N'A7AH6226-PR2', N'0', N'消化', NULL, N'YGMJ20250307-07', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'2.0000', N'0.7800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'473', N'202503070044', N'修理模具', N'A7AH6227-PR2', N'A7AH6227-PR2', N'ADJUSTING PLATE', N'A7AH6227-PR2', N'0', N'消化', NULL, N'YGMJ20250307-08', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'3.4000', N'0.6900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'474', N'202503070045', N'修理模具', N'
A7AH6232-PR2
', N'A7AH6232-PR2', N'RAIL LEFT', N'A7AH6232-PR2', N'0', N'消化', NULL, N'YGMJ20250307-09', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'3.0000', N'0.8400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'475', N'202503070046', N'修理模具', N'A7AH7061-PR', N'A7AH7061-PR', N'ADJUSTING PLATE', N'A7AH7061-PR', N'0', N'消化', NULL, N'''14-09-13', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'3.0000', N'1.1300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'476', N'202503070047', N'修理模具', N'A7AH7096-PR', N'A7AH7096-PR', N'EARTH PLATE:REGIST', N'A7AH7096-PR', N'0', N'消化', NULL, N'''17-02-06', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'1.9000', N'0.5500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'477', N'202503070048', N'修理模具', N'A7AH7097-PR', N'A7AH7097-PR', N'GROUND PLATE:REGIST', N'A7AH7097-PR', N'0', N'消化', NULL, N'YGMJ20250307-10', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'1.9000', N'0.5500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'478', N'202503070049', N'修理模具', N'IC011055-PR', N'IC011055-PR', N'BKT:RESTRAINT:SCANNER', N'IC011055-PR', N'0', N'消化', NULL, N'YGMJ20250307-11', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'1.4000', N'0.3800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250138', N'479', N'202503070051', N'修理模具', N'ZC011702-PR', N'ZC011702-PR', N'PLATE GROUND SCANNER', N'ZC011702-PR', N'0', N'消化', NULL, N'YGMJ20250307-12', N'连续模', NULL, N'3月末', N'10', N'瑞利杰', N'1.9000', N'0.5400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250150', N'480', N'202503070076', N'5处冲方孔取消，一处料边切料，4处翻孔降低0.8mm，一处翻孔取消', N'0020105025', N'0020105025', N'DES01490694/A.001', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240263', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.4600', NULL, N'成本评估不含试模费
详见附件')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250150', N'481', N'202503070082', N'侧冲孔底部的R角更改', N'0020105105', N'0020105105', N'DES01491169/A.002
CEB12SWDUTWGU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240279', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.4000', NULL, N'成本评估不含试模费
详见附件')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'250551', N'482', N'202503120020', N'在1413358基础上派生新机种，3处M5螺纹孔位置移动。', N'1413358', N'1413358', N'底座连接支架\RSAG8.038.53429-02\ROH', N'底座连接支架', N'0', N'消化', NULL, N'M240317', N'连续模', NULL, N'D+15', N'20', N'瑞利杰', N'3.1000', N'3.2544', NULL, N'派生后物料号客户未提供')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251131', N'483', N'202503190057', N'增加冲孔4处，修改切边8处，修改凸包1处，翻边调整6处
预计修改模板20块；修改 新作修改零70件', N'IMJ6370020008D2404000013-003', N'2401204', N'X04010584', N'箱体', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240162', N'工程模', NULL, N'D+7', N'0', N'待定', N'3.9320', N'3.9320', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251131', N'484', N'202503190060', N'增加冲孔4处，去下3处特征
预计修改模板15块；修改 新作修改零17件 ,', N'日本热泵洗烘一体机', N'24235472423548', N'X04010602
X04010603', N'左上加强件右上加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240178', N'连续模', NULL, N'D+7', N'0', N'客户', N'1.7500', N'1.7500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251131', N'485', N'202503190059', N'增加冲孔2处，1处抽芽
预计修改模板15块；修改 新作修改零21件 ,', N'日本热泵洗烘一体机', N'2423551', N'X04010604', N'左下加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240179', N'工程模', NULL, N'D+7', N'0', N'客户', N'1.2500', N'1.2500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251131', N'486', N'202503190056', N'增加冲孔2处，1处抽芽
预计修改模板15块；修改 新作修改零21件 ,', N'日本热泵洗烘一体机', N'2423552', N'X04010605', N'右下加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240180', N'工程模', NULL, N'D+7', N'0', N'客户', N'1.0500', N'1.0500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251131', N'487', N'202503190058', N'6处成形修改，切边 成形调整
预计修改模板20块；修改 新作修改零30件 ,', N'日本热泵洗烘一体机', N'2423554', N'X04010606', N'前中加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240182', N'工程模', NULL, N'D+7', N'0', N'客户', N'2.4500', N'2.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251131', N'488', N'202503190061', N'增加冲孔2处，1处抽芽
预计修改模板15块；修改 新作修改零21件 ,', N'日本热泵洗烘一体机', N'2423562', N'X04010609', N'运输加强件下', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240184', N'工程模', NULL, N'D+7', N'0', N'客户', N'1.0500', N'1.0500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251147', N'489', N'202503190103', N'新增 P7 P8', N'H7B12492', N'H7B12492', N'电机支架', N'电机支架', N'0', N'消化', NULL, N'YGMJ20250319', N'工程模', NULL, N'D+30', N'0', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'自制 

目的：自动化连体，提高工作效率。')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251194', N'490', N'202503200001', N'2次模具已生产41万次冲针凹模套磨损严重毛刺多导致产品压印多，频繁断针，质量损失大，每天维修停机影响生产定单，需要更换备件保障生产', N'XYJ-1124062', N'0030103583', N'80扩容12KG', N'内桶料片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240107', N'工程模', NULL, N'D+26', N'0', N'客户', N'5.5000', N'4.0463', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251401', N'491', N'202503210061', N'压筋形象更改，两款压筋形象可快换镶块', N'0020101863', N'0020101863', N'2023121869556
ES01123572/A.001
CE0HU6E0H', N'外壳后U型2', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240005', N'工程模', NULL, N'D+30', N'0', N'客户', N'3.6000', N'2.6772', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251480', N'492', N'202503220037', N'2侧折弯角度更改，蓝色为设变后产品', N'2149843', N'2149843', N'B04061390', N'隔板梁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240321', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.8700', N'0.8700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'251621', N'493', N'202503220042', N'产品减料2mm', N'24629112464841', N'24629112464841', N'B05201532', N'左/右固定卡片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250024', N'连续模', NULL, N'D+5', N'0', N'客户', N'0.5600', N'0.4520', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'252039', N'494', N'202503280025', N'4处型面更改', N'XYJ-1124092', N'0030103981', N'XQS100-MBED686
DES01230283/A.002', N'内桶料片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240141', N'工程模', NULL, N'D+26', N'0', N'客户', N'2.8000', N'3.1979', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'253513', N'495', N'202504110095', N'增加喇叭安装接口(并做快换结构，做有接口无接口2种）', N'0020105025', N'0020105025', N'DES01490694/A.001', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240263', N'工程模', NULL, N'D+35', N'0', N'客户', N'4.1000', N'4.7790', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'253907', N'496', N'202504160006', N'侧板因图纸要求大平面平整度1.5MM，前期平整度按照1.5MM进行了全流程验收，因出现市场客诉侧板与前板错台，需对模具进行平整度优化，控制在端边平整度1mm之内。', N'024022270736', N'0180100436', N'M31124E6850A~D', N'左侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240055', N'工程模', NULL, N'D+26', N'0', N'客户', N'3.0000', N'3.3143', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'253907', N'497', N'202504160007', N'侧板因图纸要求大平面平整度1.5MM，前期平整度按照1.5MM进行了全流程验收，因出现市场客诉侧板与前板错台，需对模具进行平整度优化，控制在端边平整度1mm之内。', N'024022270736', N'0180100437', N'M31124E6849A~D', N'右侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240054', N'工程模', NULL, N'D+26', N'0', N'客户', N'3.0000', N'3.3143', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'254060', N'498', N'202504170055', N'前上加强件增加一处50*2ó的方孔。', N'日本热泵洗烘一体机', N'2423555', N'X04010607', N'前上加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240181', N'工程模', NULL, N'D+7', N'20', N'客户', N'0.8090', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'254071', N'499', N'202504170051', N'料边更改
P2:冲头新制1件，上夹板，脱料板，下模板，下垫板，下模座翻修加大孔
P4:新制冲头2件，上夹板翻割，新加入子4件，脱料板翻铣，新加入子4件，下模板翻割，新加入子4件，下模座翻铣落料孔
。P2原模板修改增加镶块完成冲孔移位。P2和P4修改模板新制镶块冲头完成切边修改', N'BCD-509W', N'2440870', N'F1导轨左支架

2次设变（ 25.01.15/ 25.03.26）', N'F1导轨左支架', N'客户量产我司无库存', N'户量产我司无库存', NULL, N'M240253', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.9515', N'2.1509', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'254071', N'500', N'202504170052', N'料边更改
P2:冲头新制1件，上夹板，脱料板，下模板，下垫板，下模座翻修加大孔
P4:新制冲头2件，上夹板翻割，新加入子4件，脱料板翻铣，新加入子4件，下模板翻割，新加入子4件，下模座翻铣落料孔
。P2原模板修改增加镶块完成冲孔移位。P2和P4修改模板新制镶块冲头完成切边修改。', N'BCD-509W', N'2440871', N'F1导轨右支架

2次设变（ 25.01.15/ 25.03.26）', N'F1导轨右支架', N'户量产我司无库存', N'户量产我司无库存', NULL, N'M240254', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.9515', N'2.1509', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'254071', N'501', N'202504170053', N'：共12处孔位移动3mm，2处料边减料2.5mm  2处缺口移动3mm
 P1:上夹板翻割，新加入子4件。上脱板翻铣，新加入子4件。下模板翻割新加入子4件。下模座翻铣落料孔。
P2:上夹板翻割，新加入子2件，上模板新加入子2件，内脱板翻割，内脱板翻铣，新加入子2件，下模板翻割新加入子2件，
下模座翻修落料孔。上模新制入块2件，内脱板新制入块2件，下模板新制入块4件，外脱板翻修入子新加2个小入子              
P2原模板修改增加镶块完成冲孔移位。P2和P4修改模板新制镶块冲头完成切边修改', N'BCD-509W', N'2440872', N'F2导轨左支架

2次设变（ 25.01.15/ 25.03.26）', N'F2导轨左支架', N'户量产我司无库存', N'户量产我司无库存', NULL, N'M240255', N'工程模', NULL, N'D+7', N'20', N'客户', N'2.7120', N'2.7306', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'254071', N'502', N'202504170054', N'：共12处孔位移动3mm，2处料边减料2.5mm  2处缺口移动3mm
 P1:上夹板翻割，新加入子4件。上脱板翻铣，新加入子4件。下模板翻割新加入子4件。下模座翻铣落料孔。
P2:上夹板翻割，新加入子2件，上模板新加入子2件，内脱板翻割，内脱板翻铣，新加入子2件，下模板翻割新加入子2件，
下模座翻修落料孔。上模新制入块2件，内脱板新制入块2件，下模板新制入块4件，外脱板翻修入子新加2个小入子        P2
原模板修改增加镶块完成冲孔移位。P2和P4修改模板新制镶块冲头完成切边修改。', N'BCD-509W', N'2440873', N'F2导轨右支架

2次设变（ 25.01.15/ 25.03.26）', N'F2导轨右支架', N'户量产我司无库存', N'户量产我司无库存', NULL, N'M240256', N'工程模', NULL, N'D+7', N'20', N'客户', N'2.7120', N'2.7306', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'255604', N'503', N'202504220075', N'更换定位，增加避让', N'无锡滚筒内筒前后盖复制模MZB2411130017', N'12238100008382', N'TD100MS9ILZ-301032', N'内筒前盖', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240277', N'工程模', NULL, N'待定', N'0', N'客户', N'0.0000', N'0.4500', NULL, N'此改模免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'256063', N'504', N'202504260101', N'新制模板', N'JC61-06580A', N'JC61-06580A', NULL, N'JC61-06580A', N'客户量产我司库存', N'客户量产我司无库存', NULL, N'YGMJ20250426-01', N'连续模', NULL, N'D+7', N'1', N'新兴', N'0.0000', N'0.5200', NULL, N'免费抵扣新兴售后费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'256639', N'505', N'202504300049', N'BANDING 追加', N'GAMORA', N'5B222-40071', N'PLATE-ELECTRODE T2 SHAFT', N'5B222-40071', N'0', N'消化', NULL, N'M230272', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1150', N'0.0924', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'256880', N'506', N'202505050031', N'产品设变', N'GAMORA', N'5B227-40321', N'PLATE LSU SIDE', N'5B227-40321', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230283', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.1770', N'0.3324', NULL, N'“0”价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'257074', N'507', N'202505070007', N'X04010577右上加强件对应位置孔位由6.0改为46.3', N'大直径53L加强件', N'23999412399942', N'X04010576
X04010577', N'加强件/左上 右上', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240101', N'连续模', NULL, N'D+7', N'20', N'客户', N'0.9700', N'0.4230', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'257074', N'508', N'202505070008', N'增加4处方孔
取消3处圆孔
增加4处翻孔', N'大直径53L加强件', N'23999432399944', N'X04010578
X04010579', N'加强件/左下 右下', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240102', N'连续模', NULL, N'D+7', N'20', N'客户', N'2.0000', N'3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'257599', N'509', N'202505120132', N'产品尺寸变更', N'GAMORA', N'5B227-40141', N'PLATE-DUCT', N'5B227-40141', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230274', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.0715', N'0.0759', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'257599', N'510', N'202505120136', N'增加孔
形象变更', N'BATGIRL', N'JC61-08375A', N'FRAME BASE', N'JC61-08375A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230294', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.4000', N'0.3655', NULL, N'JC61-08375A设变费中有 $1000 补给 5B227-40321设变费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'257990', N'511', N'202505150058', N'增加1处M3螺纹孔，字印位置移动', N'1414284', N'1414284', N'\RSAG8.038.53482\ROH
', N'底座连接支架', N'0', N'消化', NULL, N'M250069', N'连续模', NULL, N'D+7', N'20', N'瑞利杰', N'0.8200', N'0.9718', NULL, N'攻丝机单独定价')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'258070', N'512', N'202505160026', N'派生后增加一个铆柱，增加四个铆柱焊接打磨

派生后物料号1420568', N'1413645', N'1413645', N'底座连接支架\RSAG8.038.53437\ROH', N'底座连接支架', N'0', N'消化', NULL, N'M250011', N'工程模', NULL, N'D+7', N'20', N'瑞利杰', N'0.8200', N'0.7684', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'258372', N'513', N'202505200048', N'1、取消两个翻边
2、取消缺口结构', N'86X1EE', N'1322323 ', N'RSAG8.038.9933', N'OPS导轨支架', N'0', N'消化', NULL, N'M240043', N'连续模', NULL, N'D+7', N'20', N'瑞利杰', N'5.5000', N'0.2000', NULL, N'外协传智改模')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'258372', N'514', N'202505200049', N'1、取消两个翻边
2、取消缺口结构', N'86X1EE', N'1322322 ', N'RSAG8.038.9932', N'OPS导轨支架', N'0', N'消化', NULL, N'M240042', N'连续模', NULL, N'D+7', N'20', N'瑞利杰', N'5.5000', N'0.2000', NULL, N'外协传智改模')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'258468', N'515', N'202505210005', N'2处冲方孔加大，2处冲圆孔给为椭圆孔，1处型面更改', N'XYJGZ-1125172', N'0020105020', N'DES01512457/E
XQGL125-MBLDE697WU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240270', N'工程模', NULL, N'D+36', N'0', N'客户', N'4.4000', N'3.7583', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'258679', N'516', N'202505230009', N'센서 조립부 2개소 형상변경
Clamp hole 추가
Hole 위치 이동 : ↑ 방향 2mm 
                                 ← 방향 4mm 
LEVER 조립부 형상변경 : 3D Data 참조
', N'BATGIRL', N'57A37-00051', N'FRAME-FRONT', N'57A37-00051', N'0', N'消化', NULL, N'M230288', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.2350', N'0.2028', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'258679', N'517', N'202505230010', N'센서 조립부 형상변경
Ф4 HOLE 6개소 크기변경
Ф4   -> Ф4 .1
Engrave change
X01 -> X02
', N'BATGIRL', N'58D75-00005', N'FRAME-REAR H', N'58D75-00005', N'0', N'消化', NULL, N'M230286', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.2800', N'0.2717', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'259101', N'518', N'202505270110', N'产品设变
', N'GAMORA', N'5B227-40094', N'FRAME-REAR', N'5B227-40094', N'0', N'消化', NULL, N'M230264', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.3600', N'0.4055', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'259272', N'519', N'202505290010', N'2处方孔加大', N'XYJ-1124243', N'0020105165', N'DES01537623/A.001
CE B13SWVCURSEU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240307', N'工程模', NULL, N'D+25', N'0', N'客户', N'0.0000', N'1.2543', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'259439', N'520', N'202505300041', N'扬声器安装口加大', N'XYJ-1124242', N'0020105153', N'DES01527259/A.002
CZ B12SWNVS12YTTLCU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240306', N'工程模', NULL, N'D+19', N'0', N'客户', N'3.2000', N'2.5312', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'259660', N'521', N'202506030094', N'取消部分翻孔，增加冲孔选冲，共2个机型', N'XYJGZ-1125180', N'0030104047', N'DES01493579/C
XQB130-BS53D', N'内桶料片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240267', N'工程模', NULL, N'D+18', N'0', N'客户', N'2.0000', N'1.6046', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'259958', N'522', N'202506060006', N'3处圆孔改为腰圆孔', N'XYJ-1124242', N'0020105153', N'DES01527259/A.002
CZ B12SWNVS12YTTLCU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240306', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.2486', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'260228', N'523', N'202506090082', N'产品设变', N'GAMORA', N'5B227-40113', N'FRAME FRONT', N'5B227-40113', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230261', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.2400', N'0.3060', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'260320', N'524', N'202506100047', N'Screw 체결 금지 표시 추가', N'BATGIRL', N'58D75-00009', N'PLATE-SUPPORT SCAN LF H', N'58D75-00009', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230287', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.0259', N'0.0497', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'260412', N'525', N'202506110132', N'图示2孔位各向箭头方向移动1.6mm', N'2457310', N'2457310', N'X04010636', N'侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240339', N'工程模', NULL, N'D+7', N'20', N'客户', N'0.0000', N'0.0680', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'260535', N'526', N'202506120109', N'产品设变', N'BATGIRL', N'58D75-00005', N'FRAME-REAR H', N'58D75-00005', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230286', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.2400', N'0.2124', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'261304', N'527', N'202506210016', N'2处冲方孔加大，3处冲圆孔改为椭圆孔，1处型面更改', N'XYJGZ-1125190 ', N'0020105280', N'DES01565553/A.002
XQGL120-MBDB697SU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250047', N'工程模', NULL, N'D+28', N'0', N'客户', N'3.2000', N'2.6781', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'261413', N'528', N'202506230013', N'移动1MM', N'GAMORA', N'5B222-40063', N'PLATE-GROUND YMC', N'5B222-40063', N'0', N'消化', NULL, N'M230271', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1050', N'0.0966', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'261413', N'529', N'202506230011', N'移动1MM', N'GAMORA', N'5B222-40056', N'PLATE-GROUND HV T1', N'5B222-40056', N'0', N'消化', NULL, N'M230269', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.0850', N'0.7030', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'261764', N'530', N'202506260027', N'新增孔位
', N'前板', N'2352393 ', N'前板', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230191', N'工程模', NULL, N'D+7', N'20', N'客户', N'0.7800', N'0.5100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'262140', N'531', N'202506300212', N'1、新增2个新机种（门锁孔处不同）
2、增加3处冲孔， 过滤孔取消', N'前板', N'MST 70068298 N.O FRONT PNL GP', N'4300014409', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250016', N'工程模', NULL, N'D+7', N'20', N'客户', N'2.4000', N'0.5350', NULL, N'2次设变合并定价')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'262140', N'532', N'202506300221', N'新加冲头', N'MST 70071269 N.O EOLIZED DRUM 前法兰 GP', N'MST 70071269 N.O EOLIZED DRUM 前法兰 GP', N'MST 70071269 N.O EOLIZED DRUM 前法兰 GP', N'前法兰', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240330', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.5000', N'1.1392', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'262140', N'533', N'202506300223', N'原材料备用', N'原材料备用', N'原材料备用', N'原材料备用', N'原材料备用', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240329-31 M250016 ', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.3519', N'0.3519', NULL, N'厂内模号M240329-31
M250016 4套模具样件原材料费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'262140', N'534', N'202506300224', N'侧板样件 150*2
前板样件 200
后板样件 150
法兰样件 150', N'侧板样件 150*2
前板样件 200
后板样件 150
法兰样件 150', N'侧板样件 150*2 前板样件 200 后板样件 150 法兰样件 150', N'侧板样件 150*2
前板样件 200
后板样件 150
法兰样件 150', N'侧板样件 150*2
前板样件 200
后板样件 150
法兰样件 150', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240329-31 M250016', N'工程模', NULL, N'D+7', N'0', N'客户', N'1.0000', NULL, NULL, N'厂内模号M240329-31
M250016 4套模具样品费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'262316', N'535', N'202504250075', N'设变内容：1款产品长度492改成494，2款产品两头圆孔改成椭圆孔，2款产品两侧增加缺口
P1:翻修模板4件，新制冲头和入子共9件
P2:新制管位3件，翻修模板1件', N'创新平台297', N'2453289', N'L04052162', N'底部加强铁(BD297)', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240294', N'工程模', NULL, N'D+7', N'20', N'待定', N'1.2769', N'0.7779', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'262317', N'536', N'202507020110', N'取消2处冲方孔，新增4处冲孔，1处型面和料边更改--追加2处圆孔加大', N'前板', N'0020105280', N'DES01565553/A.002
XQGL120-MBDB697SU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250047', N'工程模', NULL, N'D+21', N'0', N'客户', N'4.7000', N'3.1753', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'263595', N'537', N'202507180020', N'产品2处减料', N'XYJGZ-1125226 ', N'0020105096', N'DES01518405/C
CE AB13SWVTHXU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240287', N'工程模', NULL, N'D+21', N'0', N'客户', N'3.1000', N'2.2939', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'263841', N'538', N'202507210159', N'增加定位', N'XYJ-1124091', N'0030103982', N'XQS100-MBED686
DES01225124/A.001', N'法兰盘', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240142', N'工程模', NULL, N'D+37', N'0', N'客户', N'1.7000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'263872', N'539', N'202507210161', N'新制脱料板 2件
新制异形冲头五件', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEET', N'JC61-08567A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210185', N'工程模', NULL, N'D+7', N'0', N'起和', N'1.8584', N'0.8656', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'264202', N'540', N'202507250005', N'增加蜂窝孔', N'XYJ-1124236', N'0020105100', N'DES01498645/A.001
CE AB13SWNTLXU1', N'铁台面板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240291', N'工程模', NULL, N'D+20', N'0', N'客户', N'2.2000', N'1.5255', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'264222', N'541', N'202507240017', N'1次设变增加2处冲孔
2次设变增加2处冲孔
详见左图', N'渤海法式', N'2444541', N'B04051483', N'加强铁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240282', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.3000', N'1.3108', NULL, N'2次设变合并定价
20250603/20250715')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'264223', N'542', N'202507250027', N'1次设变增加2处冲孔
2次设变增加2处冲孔
详见左图', N'渤海法式', N'2444541', N'B04051483', N'加强铁', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240282', N'工程模', NULL, N'D+7', N'20', N'待定', N'1.3000', N'1.3108', NULL, N'2次设变合并定价
20250603/20250715')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'264225', N'543', N'202507250030', N'增加2个让位，增加3处冲孔。', N'2467826', N'2467826', N'B04091420', N'压缩机支撑板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250090', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.4000', N'1.4464', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'264691', N'544', N'202507310131', N'2处翻孔移位', N'2467814', N'2467814', N'B04041578', N'箱底顶板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250088', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.4000', N'1.4916', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'264991', N'545', N'202508040060', N'增加图示2处抽芽孔，1处接地。取消图示原孔位', N'干衣机', N'2174433', N'后背板', N'2174433', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M200063', N'工程模', NULL, N'D+7', N'20', N'客户', N'0.6370', N'0.6370', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'264991', N'546', N'202508040061', N'按图增加避位', N'美式24寸干衣机', N'2430992', N'X04030730', N'顶盖板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240212', N'工程模', NULL, N'D+7', N'20', N'待定', N'0.4830', N'0.4830', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'265312', N'547', N'202508060059', N'3处凸包加大
4处刀口更改
', N'GAMORA', N'5B227-40321', N'PLATE LSU SIDE', N'5B227-40321', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230283', N'工程模', NULL, N'2025.08.09', N'按照客户要求提供', N'新兴', N'0.0000', N'0.1779', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'548', N'202508190054', N'老化模具修理', N'A7971004', N'A7971004', N'BOTTOM PLATE', N'A7971004', N'0', N'正常消化', NULL, N'16-01-10', N'工程模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'6.5000', N'2.9041', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'549', N'202508190055', N'老化模具修理', N'A7971310', N'A7971310', N'BKT:LV', N'A7971310', N'0', N'正常消化', NULL, N'YGMJ20250819-1', N'连续模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'5.5000', N'1.7741', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'550', N'202508190056', N'老化模具修理', N'A7971371', N'A7971371', N'BKT:MFP PCB', N'A7971371', N'0', N'正常消化', NULL, N'15-10-33 ', N'连续模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'3.9000', N'1.1639', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'551', N'202508190057', N'老化模具修理', N'A7976030', N'A7976030', N'MOUNTING PLATE', N'A7976030', N'0', N'正常消化', NULL, N'15-10-35 ', N'连续模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'3.8000', N'0.9718', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'552', N'202508190058', N'老化模具修理', N'A7AH1321', N'A7AH1321', N'MOUNTING PLATE', N'A7AH1321', N'0', N'正常消化', NULL, N'YGMJ20250819-2', N'连续模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'3.8000', N'0.9944', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'553', N'202508190059', N'老化模具修理', N'A7AH1634', N'A7AH1634', N'COVER PLATE LOWER', N'A7AH1634', N'0', N'正常消化', NULL, N'14-09-37', N'工程模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'3.0000', N'1.2091', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'554', N'202508190060', N'老化模具修理', N'A7AH2611', N'A7AH2611', N'FRAME LOWER', N'A7AH2611', N'0', N'正常消化', NULL, N'YGMJ20250819-3', N'工程模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'7.7000', N'2.9380', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'555', N'202508190061', N'老化模具修理', N'A7AH7200', N'A7AH7200', N'FRAME', N'A7AH7200', N'0', N'正常消化', NULL, N'14-09-15', N'工程模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'5.9000', N'2.3843', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266281', N'556', N'202508190062', N'老化模具修理', N'ACM11370', N'ACM11370', N'BKT:ELEC', N'ACM11370', N'0', N'正常消化', NULL, N'19-12-05', N'工程模', NULL, N'2025/09/15', N'0', N'瑞利杰', N'5.9000', N'0.9153', NULL, N'‘0’代表数量待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266329', N'557', N'202508190078', N'   형상변경 : 파손부 R 변경(R0.5 → R1.5), 폭 증가 (2 → 3 mm)   ', N'GAMORA', N'5B227-00014', N'SPRING-SKEW', N'5B227-00014', N'0', N'消化', NULL, N'M230277', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1120', N'0.1034', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'266658', N'558', N'202508250006', N'量产处变更，重新匹配压机参数', N'0020105124', N'0020105124', N'DES01553364/A.002', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250001', N'工程模', NULL, N'D+7', N'0', N'客户', N'9.8000', N'8.3620', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'268280', N'559', N'202509110004', N'翻边加高0.5mm，4个方孔向下移动0.5mm
', N'2490542', N'2490542', N'X04020470', N'前板', N'0', N'0', NULL, N'M250118', N'工程模', NULL, N'D+7', N'0', N'待定', N'0.0000', N'0.5810', NULL, N'样件数量“0”代表待定 此改模免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'268539', N'560', N'202509130147', N'两个小投衣口翻孔高度由9.9改为8.0，2处5.0冲孔改为5.7', N'XYJ-1125251', N'0020105020', N'DES01737416/A
XQGL120-BLDV696SU1', N'前板', N'0', N'消化', NULL, N'M250104', N'工程模', NULL, N'D+19', N'0', N'客户', N'2.0000', N'2.1131', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'268734', N'561', N'202509160057', N'新制止挡板', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEET', N'JC61-08567A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M210185', N'工程模', NULL, N'D+7', N'0', N'起和', N'0.4500', N'0.1400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'269690', N'562', N'202509270003', N'新制2块脱料板', N'JC61-03638A', N'JC61-03638A', N'新制2块脱料板', N'JC61-03638A', N'0', N'0', NULL, N'17-05-21', N'工程模', NULL, N'2025.10.11', N'0', N'新兴', N'0.0000', N'0.7900', NULL, N'此模版免费，最终定价抵扣新兴售后费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'269690', N'563', N'202509270004', N'新制1块脱料板', N'JC61-04436A', N'JC61-04436A', N'FRAME RIGHT
', N'JC61-04436A', N'0', N'0', NULL, N'M210137', N'工程模', NULL, N'2025.10.11', N'0', N'新兴', N'0.0000', N'0.4600', NULL, N'此模版免费，最终定价抵扣新兴售后费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'269949', N'564', N'202509290017', N'更改6处冲孔形象', N'JC61-08754A', N'JC61-08754A', N'JC61-08754A', N'JC61-08754A', N'0', N'0', NULL, N'18-12-34', N'连续模', NULL, N'D+7', N'0', N'客户', N'1.2000', N'0.9300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'271323', N'565', N'202510080032', N'290合金铜 
前盖新制上下模', N'8193内筒前盖', N'12238100008193', N'MFN100-UU1205B_D02E-EU_NC-301032', N'8193前盖', N'0', N'0', NULL, N'M250106', N'工程模', NULL, N'D+7', N'0', N'客户', N'6.7106', N'3.2700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'271444', N'566', N'202510080046', N'SIZE 变更
形象变更
', N'GAMORA', N'5B222-40061', N'PLATE-GROUND DRIVE', N'5B222-40061', N'0', N'0', NULL, N'M230265', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.1415', N'0.0952', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'272034', N'567', N'202510140063', N'两个小投衣口翻孔高度由9.9改为8.0，2处5.0冲孔改为5.7', N'XYJ-1124201', N'0020105020', N'前板', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240270', N'工程模', NULL, N'D+19', N'0', N'客户', N'2.8000', N'2.9131', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'272083', N'568', N'202510150001', N'增加凸包，冲孔移位，翻孔大小更改，增加凸米', N'BATGIRL', N'58D75-00005', N'FRAME-REAR H', N'58D75-00005', N'客户设变我司无库存', N'客户设变我司无库存', NULL, N'M230286', N'工程模', NULL, N'2025.11.03', N'0', N'新兴', N'0.4300', N'0.3628', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'272083', N'569', N'202510150002', N'增加刻印', N'BATGIRL', N'58D75-40073', N'BRACKET-LEVER JAM F', N'58D75-40073', N'客户设变我司无库存', N'客户设变我司无库存', NULL, N'M230300', N'连续模', NULL, N'2025.10.22', N'0', N'新兴', N'0.0385', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'272305', N'570', N'202510170001', N'更改2处切边，新增2出冲方孔。', N'XYJGZ-1125310
MJBG077019 ', N'0020105280', N'DES01565553/G
XQGL125-MBDE699WU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250047', N'工程模', NULL, N'D+24', N'0', N'客户', N'3.9000', N'3.7097', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'272305', N'571', N'202510170004', N'匹配黄岛二期自动化冲压设备，增加模具自动排废料功能', N'XYJGZ-1125275
MJBG076191', N'0020105100', N'DES01498645/D
CE AB13SWVTHXU1', N'铁台面板', N'户量产我司无库存', N'户量产我司无库存', NULL, N'M240291', N'工程模', NULL, N'D+22', N'0', N'客户', N'7.0000', N'6.3342', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'272834', N'572', N'202510220055', N'금형구조 개선 수정 등', N'GAMORA', N'5B227-40321', N'PLATE LSU SIDE', N'5B227-40321', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230283', N'工程模', NULL, N'D+7', N'0', N'新兴', N'0.4900', N'0.3269', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'272998', N'573', N'202510240035', N'1、9处孔移位，增加6处冲孔，增加1处翻孔，增加1处压型，2处小压型更改方向且加深
2、增加一种压型带开孔和4个翻边螺钉孔（原来压型兼容，快换镶块）', N'XYJGZ-1125318', N'0020105298', N'DES01554148/B 
XQGL125-MBDE699WU1 ', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250055', N'工程模', NULL, N'D+29', N'0', N'客户', N'14.0000', N'10.1248', NULL, N'2次设变合计定价25.06.25
25.07.14
')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'273039', N'574', N'202510240063', N'产品增加压型接口3处', N'0020104803', N'0020104803', N'DES01543205/A
彩板箱体', N'外壳后U型+后背盖板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240310', N'工程模', NULL, N'D+22', N'0', N'客户', N'3.4000', N'2.2261', NULL, N'此价格为客户报价')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'273121', N'575', N'202510250024', N'产品增加压型接口3处', N'XYJ-1124251', N'0020104803', N'DES01543190/A
彩板箱体', N'外壳后U型+后背盖板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240312', N'工程模', NULL, N'D+2', N'0', N'客户', N'0.0000', N'2.2261', NULL, N'价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'273393', N'576', N'202510290164', N'模具修改', N'D10334_REV01_TS BRACKET', N'D10334_REV01_TS BRACKET', N'TS  BRACKET
TSR BRACKET', N'TS  BRACKETTSR BRACKET', N'0', N'消化', NULL, N'M220004', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.8400', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'273478', N'577', N'202510300014', N'新制备件
新制冲头备件866件，新制凹模套备件784件，新制弹簧50*50共52件，新制内导柱32件，新制内导套32件', N'XYJ-1124062', N'0030103583', N'80扩容12KG', N'内桶料片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240107', N'工程模', NULL, N'D+24', N'0', N'客户', N'6.4000', N'4.8790', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'273865', N'578', N'202511040007', N'新制脱料板1块', N'JC61-08133A', N'JC61-08133A', N'JC61-08133A', N'JC61-08133A', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20251104', N'连续模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.3900', NULL, N'此脱料板免费，最终定价抵扣新兴售后费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'274087', N'579', N'202511060111', N'新制下模座LP-1，下模内限位新制加大，压料板翻修，下垫脚移位，下托板翻修。', N'8193内筒前盖', N'12238100008193', N'MFN100-UU1205B_D02E-EU_NC-301032', N'8193前盖', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250106', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.9362', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'274364', N'580', N'202511100008', N'产品设变', N'GAMORA', N'5B227-40321', N'PLATE LSU SIDE', N'5B227-40321', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230283', N'工程模', NULL, N'D+15', N'0', N'新兴', N'0.0000', N'0.3365', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'274490', N'581', N'202511120018', N'1.조립 개선 형상수정', N'BATGIRL', N'58D75-00005', N'FRAME-REAR H', N'58D75-00005', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230286', N'工程模', NULL, N'D+10', N'0', N'新兴', N'0.0000', N'0.1297', NULL, N'"0" 代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'274490', N'582', N'202511120019', N'SCREW 조립 Hole 위치 이동', N'BATGIRL', N'57A37-00051', N'FRAME-FRONT', N'57A37-00051', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230288', N'工程模', NULL, N'D+10', N'0', N'新兴', N'0.0000', N'0.1628', NULL, N'"0" 代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'275238', N'583', N'202511240099', N'新制冲头3件
修改下模镶件3件', N'0020105298', N'0020105298', N'DES01894522/A
XQGL120-MBDB697SU1', N'外壳后U型', N'0', N'0', NULL, N'M250195', N'工程模', NULL, N'D+5', N'0', N'客户', N'0.0000', N'0.1356', NULL, N'“0”代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'275238', N'584', N'202511240100', N'新制冲头3件
修改下模镶件3件', N'0020105298', N'0020105298', N'DES01894510/A
XQGL120-MBDB697SU1', N'外壳后U型', N'0', N'0', NULL, N'M250196', N'工程模', NULL, N'D+5', N'0', N'客户', N'0.0000', N'0.1356', NULL, N'“0”代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'275352', N'585', N'202511250041', N'产品毛刺大，底部划伤', NULL, N'0030813277B', N'CE AB13SWVTHXU1', N'前板-切冲', N'0', N'消化', NULL, N'M2DB02D8049', N'工程模', NULL, N'D+15', N'0', N'瑞利杰', N'1.6500', N'2.4521', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'275380', N'586', N'202511260006', N'增加2个直径2.5mm冲孔', NULL, N'0020104692', N'DES01517870/A
GD 27SB5-S', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240284', N'工程模', NULL, N'D+5', N'0', N'客户', N'0.0000', N'1.1300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'276030', N'587', N'202512040030', N'产品设变', N'GAMORA', N'5B227-40094', N'FRAME-REAR', N'5B227-40094', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230264', N'工程模', NULL, N'2025/12/20', N'0', N'新兴', N'0.2800', N'0.3324', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'276040', N'588', N'202512040037', N'产品增加7个冲方孔', N'前板', N'0020105153', N'DES01527259/A.002
CZ B12SWNVS12YTTLCU1', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240306', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'3.9273', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'277738', N'589', N'202512160010', N'新增4处冲孔做可换', N'0020104906', N'0020104906', N'DES01909240/A
CE AB10LWTBHAU1', N'外壳后U型 ', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250213', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'1.9919', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'277738', N'590', N'202512160011', N'新增4处冲孔做可换', N'0020104906', N'0020104906', N'DES01917094/A 
XQG120-HSDE588TBU1', N'外壳后U型2', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250219', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'1.9919', NULL, N'"0"代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'277792', N'591', N'202512160073', N'新制PS-2脱料板', N'A4', N'JC61-04975A', N'BRACKET-BLADE ITB', N'CARLSEN', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M200043', N'连续模', NULL, N'D+12', N'0', N'新兴', N'0.0000', N'0.2912', NULL, N'此脱料板免费，最终定价抵扣新兴售后费用')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'277852', N'592', N'202512170054', N'1、原模具3.2米改成2.9米 ，
2、增加一套拍平模具。  ', N'GAMORA', N'5B224-40009', N'PLATE TOP COLOR', N'5B224-40009', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230281', N'工程模', NULL, N'25/12/25', N'0', N'新兴', N'0.0000', N'0.6800', NULL, N'免费成本美金')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'278227', N'593', N'202512200071', N'增加4处压筋，增加4处冲孔。', N'【询比价】WG-25086-模具维修改造(日立地产天氟地水)-C类钣金标段及标的', N'H7B12492', N'H7B12492A-J/电机支架', N'H7B12492A-J/电机支架', N'0', N'消化', NULL, N'C24006202', N'工程模', NULL, N'D+10', N'0', N'瑞利杰', N'1.7000', N'1.2024', NULL, N'青岛瑞利杰量产')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'278227', N'594', N'202512200072', N'增加4处压筋，增加4处冲孔。', N'【询比价】WG-25086-模具维修改造(日立地产天氟地水)-C类钣金标段及标的', N'H7B12492', N'H7B12492A-J/电机支架', N'H7B12492A-J/电机支架', N'0', N'消化', NULL, N'M250139', N'工程模', NULL, N'D+10', N'0', N'瑞利杰', N'1.7000', N'1.2024', NULL, N'长沙瑞利杰量产')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'278499', N'595', N'202512250152', N'孔尺寸变更 4.1mm->4.2mm
', N'BATGIRL', N'58D75-00005', N'FRAME-REAR H', N'58D75-00005', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230286', N'工程模', NULL, N'D+9', N'0', N'新兴', N'0.0000', N'0.0786', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'278592', N'596', N'202512260015', N'1.箱体顶部增加四处通子孔，一处抽芽孔，
2.箱体背剖赠刀03处6.5×9mm方子，，
3.箱体背部增加3处6mm通子孔，
详见图纸', N'2489638', N'2489638', N'X04010655', N'箱体', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250117', N'工程模', NULL, N'2026/01/05', N'5', N'客户', N'3.1000', N'5.7100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'279703', N'597', N'202601090017', N'P3模具新增机种共用，新增机种较短，2头无折弯', NULL, N'0120104067', N'DES01197180/A.012
XS1B2TB8LCFB', N'内胆中部', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240274', N'工程模', NULL, N'D+15', N'0', N'客户', N'0.0000', N'1.4464', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'279709', N'598', N'202601090027', N'阴影部分需减料。', N'前板', N'2352393 ', N'前板', N'前板', N'0', N'消化', NULL, N'M230191', N'工程模', NULL, N'D+15', N'20', N'客户', N'2.5000', N'2.5350', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'279710', N'599', N'202601090029', N'3处冲孔由5.0改为3.5
', N'2486729', N'2486729', N'2486729', N'一体式前板', N'0', N'消化', NULL, N'YGMJ20260109', N'工程模', NULL, N'D+15', N'20', N'瑞利杰', N'0.0000', N'0.7850', NULL, N'免费')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'279867', N'600', N'202601120018', N'增加4个冲孔', N'0020105346', N'0020105346', N'DES01605116/A.001
XQG130-ABLNEU78AU1', N'外壳后U型', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250065', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'2.2035', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'280282', N'601', N'202601150010', N'更改连料点位置', N'GAMORA', N'5B222-40162', N'BRACKET-REGI REAR', N'5B222-40162', N'客户量产我司无库存', N'客户', NULL, N'M230275', N'连续模', NULL, N'D+25', N'0', N'起和', N'0.3500', N'0.3379', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'283489', N'602', N'202601200002', N'增加1处刻印，一处方孔增加R角拍毛刺，两处折弯移位。字印移位', N'G1F项目', N'2515563', N'G1F00/R00.01.01-01', N'挂墙板', N'0', N'消化', NULL, N'M250227', N'工程模', NULL, N'D+10', N'20', N'客户', N'1.1000', N'1.6328', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'283489', N'603', N'202601200003', N'新增打凸包，料边更改，字印追加', N'G1F项目', N'2513304', N'G1F00/R00.04.01.01-04', N'右端板', N'0', N'消化', NULL, N'M250226', N'连续模', NULL, N'D+10', N'20', N'客户', N'0.9000', N'1.2882', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'283489', N'604', N'202601200004', N'料边更改，1处折弯方向更改。翻孔移位，光孔改方孔，字印增加', N'G1F项目', N'2513302', N'G1F00/R00.04.01.01-03', N'右端板', N'0', N'消化', NULL, N'M250225', N'连续模', NULL, N'D+10', N'20', N'客户', N'0.9300', N'1.4577', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'283489', N'605', N'202601200005', N'字印更改', N'G1F项目', N'2513301', N'G1F00/R00.04.01.01-02', N'右端板', N'0', N'消化', NULL, N'M250224', N'连续模', NULL, N'D+10', N'20', N'客户', N'0.0700', N'0.0678', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'283652', N'606', N'202601210110', N'增加1处拍平孔', N'MJBG081786', N'0180100669', N'DES00805360/F 
HD100-BQ611U1 泛欧', N'后板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M3CB05E2196A', N'工程模', NULL, N'D+45', N'0', N'客户', N'1.9000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'284799', N'607', N'202602040013', N' 型面更改，增加1处翻孔', N'2489638', N'2489638', N'X04010655', N'箱体', N'0', N'消化', NULL, N'M250117', N'工程模', NULL, N'2025/02/26', N'0', N'待定', N'5.0000', N'5.0291', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'286241', N'608', N'202602090069', N'增加镶块', N'86X1EE', N'20218034', N'RSAG8.038.9932', N'OPS导轨支架', N'0', N'消化', NULL, N'M240042', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.7500', N'0.4000', NULL, N'派生品原物料号：1421523
产品单价不变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'286241', N'609', N'202602090070', N'增加镶块', N'86X1EE', N'20218773', N'RSAG8.038.9933', N'OPS导轨支架', N'0', N'消化', NULL, N'M240043', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.7500', N'0.4000', NULL, N'派生品原物料号：1421532
产品单价不变')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'287329', N'610', N'202603020045', N'22处冲孔加大 增加2处刻印', N'20177767', N'20177767', N'N2030001569V01\黑', N'冲压外壳\盒', N'0', N'消化', NULL, N'M250289', N'工程模', NULL, N'D+7', N'0', N'瑞利杰', N'2.3000', N'1.2600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'287502', N'611', N'202603040040', N'1.改造2个工序模具总模高555mm(P1上模垫脚增加70mm，P2上模垫脚增加70mm)   
 2.内部增加气缸定位每个模具3个共计6个
3.下脚料配备接废料盒
4.所有冲头 快换镶块提供备件冲头一套

P1:匹配模高555mm，新制上垫脚8件。增加气缸定位3个。上模板翻修，下模板翻修，下模座翻修，新制定位3个，新购气缸3个。新制镶块。配备接废料盒7个。
P2:匹配模高555mm，新制上垫脚8件。增加气缸定位3个。上模板翻修，下模板翻修，下模座翻修，新制定位3个，新购气缸3个。新制镶块。

      凹模套-A-16-D8-D2.57-30L-35PCS   凹模套-A-17-D10-D4.57-30L-6PCS  凹模套-A-18-D12-D5.07-30L-3PCS
  ', N'XYJ-1125108', N'0030104094', N'DES01639739/A.001
HWM180-B2138B 泰国', N'内桶料片', N'0', N'消化', NULL, N'M250059', N'工程模', NULL, N'D+12', N'0', N'客户', N'0.0000', N'3.4640', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'287718', N'612', N'202603060055', N' 6处刀口更改，冲孔加大', N'XYJ-1125586', N'0020106059', N'DES02095452/A.001
XQG200-MHBLEU99U1 ', N'外壳左侧板 ', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250301', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'1.6950', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'287718', N'613', N'202603060056', N' 6处刀口更改，冲孔加大', N'XYJ-1125587', N'0020106060', N'DES02095450/A.001 
XQG200-MHBLEU99U1 ', N'外壳右侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250302', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'1.4690', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'287942', N'614', N'202603100009', N'P2:下模翻铣R角处避位。下模板翻修 ,新加镶件6件。下垫板、下夹板、下模座、下垫脚翻修落料孔。上模翻铣R角，上模镶件翻修，脱料板翻修。上模氮气弹簧移位，新加1个氮气弹簧。上夹板翻修新加入子，新制冲头2件，新加模座镶件2件。上模座翻修。
P3:新制下模斜冲刀口镶块2件，新制斜冲脱料板镶块2件，新制斜冲冲头2件。
', N'前封门', N'MINNI-QFM1O6', N'MINNI-QFM1O6', N'前封门', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M260013', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'1.4351', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'288023', N'615', N'202603130023', N'1处压型更改，增加4处冲圆孔，增加1处限位凸起。', N'后护板', N'0020106016', N'DES02095990/A.002
XQGL140-MBE799TWU1', N'后护板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250293', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'2.8928', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'288056', N'616', N'202603110214', N'3处切边减料', N'-', N'0020106020', N'DES02115724/A.001 
XQGL125-MHBE795WU1', N'外壳左侧板 ', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M260017', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'1.3447', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'288056', N'617', N'202603110215', N'4处切边减料', N'-', N'0020106021', N'DES02115722/A.001
XQGL125-MHBE795WU1 ', N'外壳右侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M260018', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'1.4464', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'288939', N'618', N'202603210007', N'新制 模板2件', N'N2030000606', N'2145437', N'N2030000606', N'内筒料片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'YGMJ20260321', N'工程模', NULL, N'D+7', N'20', N'客户', N'1.5000', N'1.7789', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'288939', N'619', N'202603210008', N'增加2处型面，冲孔和切边变更。变更Z型加强件,一处冲方孔缩小0.3mm', N'N2030000606', N'2373348', N'N2030000606', N'前板 ', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M230238 ', N'工程模', NULL, N'D+7', N'20', N'客户', N'5.1000', N'4.4522', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289054', N'620', N'202603230111', N'增加1处翻边和螺钉通孔，翻边加宽8mm，增加沉头螺钉固定孔', N'XYJ-1126002', N'0020106020', N'DES02115724/A.001 
XQGL125-MHBE795WU1', N'外壳左侧板 ', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M260017', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'2.5764', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289054', N'621', N'202603230112', N'增加1处翻边和螺钉通孔，翻边加宽8mm，增加沉头螺钉固定孔', N'XYJ-1126002', N'0020106021', N'DES02115722/A.001
XQGL125-MHBE795WU1 ', N'外壳右侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M260018', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'2.9606', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289080', N'622', N'202603230120', N'新制冲头624个', NULL, N'0030103583', N'80扩容12KG', N'内桶料片', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M240107', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.0000', N'0.9360', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289275', N'623', N'202603250002', N'增加1个冲方孔，刻印位置更改', N'2014406520144064', N'2014406520144064', N'N2030000749/N2030000748', N'左右上加强件', N'0', N'消化', NULL, N'M250250', N'连续模', NULL, N'D+7', N'0', N'瑞利杰', N'0.3000', N'0.8475', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289275', N'624', N'202603250003', N'增加1个冲孔，1处冲孔直径更改', N'20144062', N'20144062', N'N2030000746', N'右下加强件', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250252', N'工程模', NULL, N'D+7', N'0', N'客户', N'0.3000', N'0.8136', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289407', N'625', N'202603260014', N'7处切边修改', N'XYJ-1125574 ', N'0020106015', N'DES02096003/A.002
XQGL140-MBE799TWU', N'外壳右侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250294', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'2.1470', NULL, N'"0" 代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289407', N'626', N'202603260015', N'4处切边修改', N'XYJ-1125575 ', N'0020106014', N'DES02096012/A.002
XQGL140-MBE799TWU1 ', N'外壳左侧板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250295', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'1.6272', NULL, N'"0" 代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289524', N'627', N'202603270006', N'2处孔径由6改为5，新增一个冲孔', N'前封门', N'MINNI-QFM1O6', N'MINNI-QFM1O6', N'前封门', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M260013', N'工程模', NULL, N'2026/03/30', N'0', N'客户', N'0.0000', N'1.3108', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289638', N'628', N'202604010018', N'1、1处翻边孔移位
2、取消3处冲孔，一处冲圆孔移位15mm', NULL, N'0020105883', N'DES01828117/A.002 
XQG160-MHBLEU95U1', N'后护板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250236', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'2.5312', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'289638', N'629', N'202604010019', N'1、1处翻边孔移位
2、取消3处冲孔，一处冲圆孔移位15mm', NULL, N'0020106077', N'DES02095447/A.001
XQG200-MHBLEU99U1', N'后护板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M260003', N'工程模', NULL, N'D+10', N'0', N'客户', N'0.0000', N'2.8137', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t1] ([taskid], [itemid], [sb_tupian], [sb_nr], [jx], [wl_no], [wl_ms], [prd_name], [kc_num], [kc_clfs], [zb_no], [mj_no], [gc_lx], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [beizhu]) VALUES (N'291155', N'630', N'202604020160', N'第一序取消过滤器门盖同出，仅落外圆大料到模座下方。第一序下模中间浮料板、冲头取消，下模新制垫板零件，要求中间废料下落，NB模块和外导柱移位
；第三序下模腿降低30mm（修），同时上模腿增加30mm（新制），氮气缸加高底座；
第四序外导柱移位；
第五序新制4个定位块。', N'XYJGZ-1126104', N'0020104692', N'DES01669426/A
676/25T', N'前板', N'客户量产我司无库存', N'客户量产我司无库存', NULL, N'M250075', N'工程模', NULL, N'D+32', N'0', N'客户', N'3.0000', N'2.8589', NULL, NULL)
GO

SET IDENTITY_INSERT [dbo].[mj_kmtz_t1] OFF
GO


-- ----------------------------
-- Auto increment value for mj_kmtz_t1
-- ----------------------------
DBCC CHECKIDENT ('[dbo].[mj_kmtz_t1]', RESEED, 630)
GO


-- ----------------------------
-- Primary Key structure for table mj_kmtz_t1
-- ----------------------------
ALTER TABLE [dbo].[mj_kmtz_t1] ADD CONSTRAINT [PK_mj_kmtz_t1] PRIMARY KEY CLUSTERED ([itemid])
WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON)  
ON [PRIMARY]
GO

