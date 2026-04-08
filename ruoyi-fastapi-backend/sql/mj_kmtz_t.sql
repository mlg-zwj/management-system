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

 Date: 07/04/2026 14:14:21
*/


-- ----------------------------
-- Table structure for mj_kmtz_t
-- ----------------------------
IF EXISTS (SELECT * FROM sys.all_objects WHERE object_id = OBJECT_ID(N'[dbo].[mj_kmtz_t]') AND type IN ('U'))
	DROP TABLE [dbo].[mj_kmtz_t]
GO

CREATE TABLE [dbo].[mj_kmtz_t] (
  [taskid] int  NOT NULL,
  [itemid] int  IDENTITY(1,1) NOT NULL,
  [tupian] nvarchar(max) COLLATE Chinese_PRC_CI_AS  NULL,
  [jx] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [wl_no] nvarchar(200) COLLATE Chinese_PRC_CI_AS  NULL,
  [wl_ms] nvarchar(200) COLLATE Chinese_PRC_CI_AS  NULL,
  [prd_name] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [zb_no] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [mj_no] varchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [gc_lx] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [gc_sl] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [qz] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [jiaoqi] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [yj_sl] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [lcc] nvarchar(50) COLLATE Chinese_PRC_CI_AS  NULL,
  [amt_1] numeric(18,4)  NULL,
  [amt_2] numeric(18,4)  NULL,
  [amt_3] numeric(18,4)  NULL,
  [cyj_up] numeric(18,4)  NULL,
  [beizhu] nvarchar(max) COLLATE Chinese_PRC_CI_AS  NULL
)
GO

ALTER TABLE [dbo].[mj_kmtz_t] SET (LOCK_ESCALATION = TABLE)
GO


-- ----------------------------
-- Records of mj_kmtz_t
-- ----------------------------
SET IDENTITY_INSERT [dbo].[mj_kmtz_t] ON
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33184', N'5', N'202008280005', N'JCSB1.4.0-7', N'JCSB1.4.0-7/CM1', N'26351293
', N'左支架二', N'JCSB项目定点通知单', N'M200007', N'连续模', N'1', N'0', N'20/11/05', N'根据客户要求', N'客户', N'17.5000', N'14.6658', N'2.8342', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33184', N'6', N'202008280006', N'JCSB1.4.0-8', N'JCSB1.4.0-8/CM1', N'26351294
', N'右支架二', N'JCSB项目定点通知单', N'M200008 ', N'连续模', N'1', N'0', N'20/11/05', N'根据客户要求', N'客户', N'17.5000', N'14.6658', N'2.8342', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33184', N'7', N'202008280007', N'JCSB1.4.0-9（10）', N'JCSB1.4.0-9（10）/CM1', N'26351292
26351291
', N'支架三/支架四', N'JCSB项目定点通知单', N'M200009 ', N'连续模', N'1', N'0', N'20/11/05', N'根据客户要求', N'客户', N'19.1000', N'14.0050', N'5.0950', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33317', N'8', N'202008290028', N'JC61-05707A', N'JC61-05707A', N'BRCKET  PBA  FAX
', N'JC61-05707A', N'8月份 备份模具价格合意邀请', N'M200001', N'连续模', N'1', N'0', N'待定', N'根据客户要求提供', N'新兴', N'3.0000', N'1.8000', N'1.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33317', N'9', N'202008290029', N'JC63-03090A', N'JC63-03090A', N'GROUND EXIT
', N'JC63-03090A', N'8月份 备份模具价格合意邀请', N'M200002', N'连续模', N'1', N'0', N'待定', N'根据客户要求提供', N'新兴', N'6.3000', N'3.6000', N'2.7000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33317', N'10', N'202008290030', N'JC61-02940A', N'JC61-02940A', N'BRACKET GUIDE CST FRONT
', N'JC61-02940A', N'8月份 备份模具价格合意邀请', N'M200003', N'连续模', N'1', N'0', N'待定', N'根据客户要求提供', N'新兴', N'3.5000', N'1.4000', N'2.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33317', N'11', N'202008290031', N'JC61-06003A', N'JC61-06003A
', N'BRACKET-DEVE GEAR
', N'JC61-06003A', N'8月份 备份模具价格合意邀请', N'M200004', N'连续模', N'1', N'0', N'待定', N'根据客户要求提供', N'新兴', N'3.6000', N'1.7000', N'1.9000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33317', N'12', N'202008290032', N'JC61-04436A', N'JC61-04436A', N'FRAME RIGHT
', N'JC61-04436A', N'8月份 备份模具价格合意邀请', N'M200005', N'工程模', N'3', N'0', N'待定', N'根据客户要求提供', N'新兴', N'23.5000', N'19.4000', N'4.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33317', N'13', N'202008290033', N'JC61-04916A', N'JC61-04916A', N'BRACKET-GEAR
', N'JC61-04916A', N'8月份 备份模具价格合意邀请', N'M200006', N'连续模', N'1', N'0', N'待定', N'根据客户要求提供', N'起和', N'9.8000', N'5.8000', N'4.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'33319', N'14', N'202008290027', N'脱料板', N'3231-00050', N'3231-00050', N'脱料板', N'新兴模板加工', N'L200001', N'连续模', N'1', N'0', N'20/09/09', N'0', N'新兴', N'0.0000', N'0.5211', N'-0.5211', N'0.0000', N'模具价格/业务费填写“0”代表价格待定  ')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'35076', N'15', N'202009010004', N'50A66FUA', N'
1247944
', N'RSAG8.038.8233\中性', N'电源板金属支架', N'BJ20200907024', N'M200010', N'连续模', N'1', N'80000', N'20/10/4', N'根据客户要求提供', N'瑞利杰', N'7.3000', N'4.4000', N'2.9000', N'1.3500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'35527', N'17', N'202009120001', N'550Y4', N'1247337', N'RSAG8_038_8203', N'金属支架', N'邮件招标', N'M200011', N'连续模', N'1', N'500', N'20/10/13', N'根据客户要求提供', N'瑞利杰', N'4.8000', N'2.4000', N'2.4000', N'0.5100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'35527', N'18', N'202009120002', N'550Y4', N'1247340', N'RSAG8_038_8205', N'金属支架', N'邮件招标', N'M200012', N'连续模', N'1', N'500', N'20/10/13', N'根据客户要求提供', N'瑞利杰', N'4.2000', N'2.2000', N'2.0000', N'0.4800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'37964', N'19', N'202009210033', N'75-U9G', N'1248087', N'RSAG8.038.8238', N'金属支架', N'邮件招标', N'M200013', N'工程模', N'4', N'10000', N'20/09/20', N'根据客户要求提供', N'瑞利杰', N'9.8000', N'5.9000', N'3.9000', N'5.8100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'37964', N'20', N'202009210034', N'75-U9G', N'1248043', N'RSAG8.038.8236', N'金属支架', N'邮件招标', N'M200014', N'工程模', N'5', N'10000', N'20/09/20', N'根据客户要求提供', N'瑞利杰', N'20.3000', N'12.2000', N'8.1000', N'17.7800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'38456', N'21', N'202009240002', N'速冷盘', N'2151760', N'2151760', N'B04091350-C', N'无招标
', N'系统生成', N'工程模', N'4', N'追加第4工程', N'20/09/30', N'根据客户要求提供', N'瑞利杰', N'0.0000', NULL, N'0.0000', NULL, N'移管模具因模具工艺未实现全周压毛边处理工艺，量产件边缘不齐，处理 工艺2-3分钟/件，为提高生产效率，追加第4工程')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39012', N'22', N'202009260005', N'86MR7A', N'1248074', N'RSAG8.041.1867', N'侧端子板 ', N'邮件招标', N'系统生成', N'工程模', N'4', N'10000', N'20/11/9', N'根据客户要求提供', N'瑞利杰', N'26.0000', N'8.5000', N'17.5000', N'17.4500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39012', N'23', N'202009260006', N'86MR7A', N'1248489', N'RSAG8.038.8263', N'连屏支架', N'邮件招标', N'系统生成', N'工程模', N'2', N'30000', N'20/11/9', N'根据客户要求提供', N'瑞利杰', N'9.1000', N'3.8000', N'5.3000', N'2.3500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39012', N'24', N'202009260007', N'86MR7A', N'1248488', N'RSAG8.038.8263', N'连屏支架', N'邮件招标', N'系统生成', N'连续模', N'1', N'30000', N'20/11/9', N'根据客户要求提供', N'瑞利杰', N'9.1000', N'3.8000', N'5.3000', N'2.1300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39152', N'25', N'202009280013', N'86MR7A', N'1248074', N'RSAG8.041.1867', N'侧端子板', N'邮件招标', N'M200017', N'工程模', N'4', N'10000', N'20/11/9', N'根据客户要求提供', N'瑞利杰', N'13.6000', N'8.5000', N'5.1000', N'8.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39152', N'26', N'202009280014', N'86MR7A', N'1248489
', N'RSAG8.038.8263', N'连屏支架', N'邮件招标', N'M200018', N'工程模', N'2', N'30000', N'20/11/9', N'根据客户要求提供', N'瑞利杰', N'4.0000', N'3.8000', N'0.2000', N'1.9600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39152', N'27', N'202009280015', N'86MR7A', N'1248488', N'RSAG8.038.8263', N'连屏支架', N'邮件招标', N'M200019', N'连续模', N'1', N'30000', N'20/11/9', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'1.5000', N'此模具不开模
与1248489共模.')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39210', N'30', N'202009240011', N'75U9G', N'1248199', N'RSAG8.038.8245', N'前壳加强梁', N'邮件招标', N'M200019', N'连续模', N'1', N'70000', N'20/11/10', N'根据客户要求提供', N'瑞利杰', N'5.8000', N'2.4500', N'3.3500', N'0.8500', N'单机用量7个')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39910', N'31', N'202010060009', N'86MR7A', N'282612', N'后壳\RSAG8.034.14', N'小后壳', N'邮件招标', N'M200020', N'工程模', N'3', N'10000', N'20/11/01', N'根据客户要求提供', N'瑞利杰', N'15.7000', N'9.4000', N'6.3000', N'20.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'39910', N'32', N'202010060010', N'86MR7A', N' 
282613', N'后壳\RSAG8.034', N'大后壳', N'邮件招标', N'M200021', N'工程模', N'4', N'10000', N'20/11/01', N'根据客户要求提供', N'瑞利杰', N'60.0000', N'51.3000', N'8.7000', N'91.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'40218', N'33', N'202010070015', N'安装板 右安装板 左', N'2162221
2162220', N'L04111641
L04111640', N'安装板 右安装板 左', N'外销定向轮开模的招标', N'M200022', N'工程模', N'3', N'1', N'20/11/20', N'根据客户要求提供', N'待定', N'6.0000', N'6.0000', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'42400', N'34', N'202010190009', N'49bm66a_1000', N'1249292', N'RSAG6.041.1869', N'侧端子板-黑', N'邮件招标', N'M200025', N'连续模', N'1', N'2000', N'20/11/16', N'根据客户要求提供', N'瑞利杰', N'5.0000', N'3.0000', N'2.0000', N'4.3000', N'建议在
19-11-28 
1220789
RSAG6.041.1843
模具上追加冲孔即可')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'42400', N'35', N'202010190010', N'49bm66a_1000', N'1249291', N'RSAG6.041.1868', N'端子板-黑', N'邮件招标', N'M200026', N'连续模', N'1', N'2000', N'20/11/16', N'根据客户要求提供', N'瑞利杰', N'4.8200', N'2.8000', N'2.0200', N'4.1000', N'建议在
19-11-29 
1220804
RSAG6.041.1845
模具上追加冲孔即可')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'42504', N'36', N'202010200001', N'HZ43E3D', N'1215198', N'RSAG8.038.7285', N'底座连接支架-左', N'邮件招标', N'M200023', N'连续模', N'1', N'100000', N'20/11/16', N'根据客户要求提供', N'瑞利杰', N'4.5000', N'4.5000', N'0.0000', N'0.6780', N'复制模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'42504', N'37', N'202010200002', N'HZ43E3D', N'1215199', N'RSAG8.038.7286', N'底座连接支架-右', N'邮件招标', N'M200024', N'连续模', N'1', N'100000', N'20/11/16', N'根据客户要求提供', N'瑞利杰', N'4.5000', N'4.5000', N'0.0000', N'0.6780', N'复制模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'44712', N'38', N'202010270034', N'治具', N'201805_SENSOEΦ3注入口尺寸', N'治具', N'治具', N'邮件模具加工', N'L200002', N'连续模', N'1', N'2', N'20/11/05', N'2', N'客户', N'0.1000', N'0.0500', N'0.0500', N'0.0000', N'客户提供材料只进行加工
数量：2个')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'44712', N'39', N'202010270035', N'治具', N'202010_SENSOEΦ2.5注入口尺寸', N'治具', N'治具', N'邮件模具加工', N'L200003', N'连续模', N'1', N'2', N'20/11/05', N'2', N'客户', N'0.1000', N'0.0500', N'0.0500', N'0.0000', N'
客户提供材料只进行加工
数量：2个
')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'44861', N'40', N'202010280003', N'85U7G', N'1250022', N'钣金支架RSAG8.038.8336', N'钣金支架', N'邮件招标85U7G-金属支架--  1250022------新品招标报价', N'M200027', N'工程模', N'2', N'30000', N'20/11/21', N'根据客户要求提供', N'瑞利杰', N'14.3000', N'8.1000', N'6.2000', N'5.6000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'45833', N'41', N'202011030001', N'58A52E', N'1250530 ', N'RSAG8.038.8376\ROH
', N'模组金属支架', N'BID20201028002', N'M200028', N'连续模', N'1', N'100000', N'20/11/28', N'根据客户要求提供', N'瑞利杰', N'4.0000', N'4.4000', N'-0.4000', N'1.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'45833', N'42', N'202010280039', N'55U7GEVS', N'1250005', N'RSAG8.038.8332\中性\ROH
', N'底座连接支架', N'BID20201028003', N'M200029', N'连续模', N'1', N'100000', N'20/11/28', N'根据客户要求提供', N'瑞利杰', N'9.0000', N'10.8000', N'-1.8000', N'8.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'46226', N'43', N'202011030016', N'65A81FEVS ', N'1250365 ', N'金属支架\RSAG8.038.8364\中性\ROH
', N'右扬声器支架', N'BID20201102003', N'M200030', N'工程模', N'4', N'10000', N'20/11/30', N'根据客户要求提供', N'瑞利杰', N'5.0000', N'3.8000', N'1.2000', N'5.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'46226', N'44', N'202011030020', N'65A81FEVS ', N'1250366 ', N'金属支架\RSAG8.038.8365\中性', N'左扬声器支架', N'BID20201102003', N'M200031', N'工程模', N'4', N'10000', N'20/11/30', N'根据客户要求提供', N'瑞利杰', N'5.0000', N'3.8000', N'1.2000', N'5.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'46226', N'45', N'202011030024', N'65A81FEVS ', N'1250367', N'金属支架\RSAG8.038.8366\中性', N'主板固定支架', N'BID20201102003', N'M200032', N'工程模', N'4', N'10000', N'20/11/30', N'根据客户要求提供', N'瑞利杰', N'12.0000', N'7.5000', N'4.5000', N'12.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'46226', N'46', N'202011030029', N'65A81FEVS ', N'1250368 ', N'金属支架\RSAG8.038.8367\中性', N'电源板固定支架', N'BID20201102003', N'M200033', N'工程模', N'3', N'30000', N'20/11/30', N'根据客户要求提供', N'瑞利杰', N'10.5000', N'6.6000', N'3.9000', N'9.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'46610', N'47', N'202011070002', N'TJ55M650', N'1249912', N'RSAG8.038.8311', N'底座转接', N'邮件招标', N'M200034', N'工程模', N'2', N'15000', N'20/12/02', N'根据客户要求提供', N'瑞利杰', N'21.3000', N'12.8000', N'8.5000', N'12.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'46798', N'48', N'202011090004', N'131618', N'131618', N'上下模座
下托板
', N'131618', N'邮件招标', N'L200004', N'工程模', N'3', N'1', N'20/11/14', N'0', N'客户', N'0.3100', N'0.3100', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'46798', N'49', N'202011090005', N'121517', N'121517', N'上下模座
下托板', N'121517', N'邮件招标', N'L200005', N'工程模', N'3', N'1', N'20/11/14', N'0', N'客户', N'0.3100', N'0.3100', N'0.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'47329', N'50', N'202010270017', N'TJ65M650', N'1249402', N'底座钣金支架
V1/C/121-2066', N'底座钣金支架', N'邮件招标', N'M200035', N'工程模', N'2', N'15000', N'20/12/08', N'根据客户要求提供', N'瑞利杰', N'25.2000', N'14.4600', N'10.7400', N'14.2500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48140', N'51', N'202011140006', N'75U9G-PRO', N' 1251309  ', N'金属支架\RSAG8.038.8403\中性\ROH
', N'金属支架', N'BID20201113003', N'M200036', N'工程模', N'3', N'20000', N'20/12/14', N'根据客户要求提供', N'瑞利杰', N'3.8000', N'2.0500', N'1.7500', N'1.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48140', N'52', N'202011140010', N'85U7G', N' 1250868 ', N'模组金属支架\RSAG8.038.8392\U\ROH
', N'模组金属支架', N'BID20201112003', N'M200037', N'连续模', N'1', N'40000', N'20/12/14', N'根据客户要求提供', N'瑞利杰', N'5.0000', N'3.4000', N'1.6000', N'1.7500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48643', N'53', N'202011210031', N'A4', N'JC61-04435A', N'BPACKE-T', N'BLUEJAY', N'邮件招标', N'M200038', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'4.9000', N'3.4000', N'1.5000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48643', N'54', N'202011210032', N'A4', N'JC63-01662A', N'GROUND-FEED EXIT', N'DURAND', N'邮件招标', N'M200039', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'12.5000', N'4.8000', N'7.7000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48643', N'55', N'202011210033', N'A4', N'JC63-01663A', N'GROUND-DADF UPPER', N'DURAND', N'邮件招标', N'M200040', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.3000', N'1.8000', N'1.5000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48643', N'56', N'202011210034', N'A4', N'JC61-02183A', N'HOUSING-HINGE_SCAN', N'COLOR', N'邮件招标', N'M200041', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'新兴', N'4.8000', N'4.3000', N'0.5000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48643', N'57', N'202011210035', N'A3', N'JC61-04853A', N'PLATE-GUIDE CASSETTE L', N'MX3,4 C', N'邮件招标', N'M200042', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'新兴', N'15.0000', N'11.2000', N'3.8000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48643', N'58', N'202011210036', N'A4', N'JC61-04975A', N'BRACKET-BLADE ITB', N'CARLSEN', N'邮件招标', N'M200043', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'11.9000', N'8.2000', N'3.7000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48643', N'59', N'202011210037', N'A4', N'JC61-05810A', N'BRACKET-FRONT', N'KINGBIRD-N', N'邮件招标', N'M200044', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.8000', N'2.6000', N'1.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'48684', N'60', N'202011210043', N'F41120005', N'F41120005', N'欧系前门板', N'F41120005', N'现场招标', N'M200045', N'工程模', N'6', N'1', N'21/01/05', N'根据客户要求提供', N'客户', N'105.0000', N'105.0000', N'0.0000', N'0.0000', N'T0:21年1月.5日
交模:21年01月20日')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49298', N'61', N'202011250003', N'F41120005', N'F41120005', N'欧系前门板', N'F41120005', N'现场招标', N'M200046', N'工程模', N'4', N'1', N'21/01/05', N'根据客户要求提供', N'客户', N'0.0000', N'0.0000', N'0.0000', N'0.0000', N'因设计排版需要增加此模号（此费用与厂内M200045 是一个合同）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49431', N'62', N'202011260099', N'1251018', N'1251018', N'模组金属支架\RSAG8.038.8397\XX\ROH
', N'模组金属支架', N'BID20201120020', N'系统生成', N'连续模', N'1', N'1000', N'20/12/20', N'根据客户要求提供', N'瑞利杰', N'3.0000', N'0.1800', N'2.8200', N'51.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49431', N'63', N'202011260100', N'1251020', N'1251020', N'模组金属支架\RSAG8.038.8398\XX\ROH
', N'模组金属支架', N'BID20201120020', N'系统生成', N'连续模', N'2', N'1000', N'20/12/20', N'根据客户要求提供', N'瑞利杰', N'3.0000', N'0.1800', N'2.8200', N'36.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'64', N'202011020016', N'LOEWE-55A81FEVS', N'
1250199
', N'底座连接支架\RSAG8.038.8349\ROH
', N'底座连接支架', N'BID20201030001', N'M200047', N'工程模', N'5', N'30000', N'20/12/23', N'根据客户要求提供', N'利浩', N'38.0000', N'20.7000', N'17.3000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'65', N'202011020024', N'LOEWE-55A81FEVS', N'1250209
', N'金属支架\RSAG8.038.8354\中性\ROH
', N'电源固定支架', N'BID20201030001', N'M200048', N'工程模', N'4', N'20000', N'20/12/23', N'根据客户要求提供', N'利浩', N'22.0000', N'10.4000', N'11.6000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'66', N'202011020029', N'LOEWE-55A81FEVS', N'1250204
', N'金属支架\RSAG8.038.8353\中性\ROH
', N'扬声器（左）支架', N'BID20201030001', N'M200049', N'工程模', N'3', N'20000', N'20/12/23', N'根据客户要求提供', N'利浩', N'5.5000', N'2.7500', N'2.7500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'67', N'202011020032', N'LOEWE-55A81FEVS', N'1250203
', N'金属支架\RSAG8.038.8352\中性\ROH
', N'扬声器（右）支架', N'BID20201030001', N'M200050', N'工程模', N'3', N'20000', N'20/12/23', N'根据客户要求提供', N'利浩', N'5.5000', N'2.7500', N'2.7500', N'0.0000', N'（1250203与1250204共模做在一个模座上）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'68', N'202011020035', N'LOEWE-55A81FEVS', N'1250202
', N'金属支架\RSAG8.038.8351\中性\ROH
', N'soundbar支架', N'BID20201030001', N'M200051', N'工程模', N'4', N'30000', N'20/12/23', N'根据客户要求提供', N'利浩', N'13.0000', N'6.6000', N'6.4000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'69', N'202011020037', N'LOEWE-55A81FEVS', N'
1250201
', N'金属支架\RSAG8.038.8350\中性\ROH
', N'硬盘支架', N'BID20201030001', N'M200052', N'工程模', N'3', N'50000', N'20/12/23', N'根据客户要求提供', N'利浩', N'7.2000', N'2.9600', N'4.2400', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'70', N'202011020038', N'LOEWE-55A81FEVS', N'1250210
', N'RSAG8.038.8355', N'WIFI支架', N'BID20201030001', N'M200053', N'连续模', N'1', N'30000', N'20/12/23', N'根据客户要求提供', N'利浩', N'5.8000', N'2.2700', N'3.5300', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'71', N'202011020040', N'LOEWE-55A81FEVS', N'
1250374
', N'金属支架\RSAG8.038.8368\黑\ROH
', N'上横梁', N'BID20201030001', N'M200054', N'工程模', N'3', N'40000', N'20/12/23', N'根据客户要求提供', N'利浩', N'8.0000', N'6.0000', N'2.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'72', N'202011020042', N'LOEWE-55A81FEVS', N'
1250286
', N'端子板\RSAG8.041.1871\黑\侧\ROH

', N'左端子板', N'BID20201030001', N'M200055', N'工程模', N'4', N'50000', N'20/12/23', N'根据客户要求提供', N'利浩', N'10.2000', N'3.9000', N'6.3000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49802', N'73', N'202011020044', N'LOEWE-55A81FEVS', N'
1250298
', N'RSAG8.041.1871', N'右端子板', N'BID20201030001', N'M200056', N'工程模', N'3', N'50000', N'20/12/23', N'根据客户要求提供', N'利浩', N'6.4000', N'2.0000', N'4.4000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49803', N'74', N'202011280031', N'治具', N'PTS 4 DISE Φ8', N'PTS 4 DISE Φ8', N'治具', N'邮件招标', N'L200006', N'连续模', N'1', N'1', N'20/1024', N'2', N'客户', N'0.3200', N'0.1000', N'0.2200', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49803', N'75', N'202011280032', N'治具', N'PECO 4 DISEΦ6.4', N'PECO 4 DISEΦ6.4', N'治具', N'邮件招标', N'L200007', N'连续模', N'1', N'1', N'20/10/24', N'2', N'客户', N'0.3200', N'0.1000', N'0.2200', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49803', N'76', N'202011280033', N'治具', N'RNTS 4 DISEΦ9.52', N'RNTS 4 DISEΦ9.52', N'治具', N'邮件招标', N'L200008', N'连续模', N'1', N'1', N'20/10/24', N'2', N'客户', N'0.3000', N'0.1000', N'0.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'49817', N'77', N'202011280034', N'ARACPA207080_01', N'ARACPA207080_01', N'ARACPA207080_01', N'ARACPA207080_01', N'邮件招标', N'M200057', N'工程模', N'2', N'1', N'2021/01/11', N'根据客户要求提供', N'客户', N'5.8000', N'3.9000', N'1.9000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'50265', N'78', N'202012010039', N'JC61-03779A', N'JC61-03779A', N'FRAME-FUSER', N'JC61-03779A', N'邮件招标', N'M200058', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'6.5000', N'4.3000', N'2.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'50265', N'79', N'202012010040', N'JC61-04438A', N'JC61-04438A', N'PLATE-IDLE-HOLDER', N'JC61-04438A', N'邮件招标', N'M200059', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'4.9000', N'4.8000', N'0.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'50489', N'80', N'202012020031', N'302RV24170-02', N'302RV24170-02', N'302RV24170-02', N'302RV24170-02', N'邮件招标', N'M200060', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.7500', N'0.5400', N'0.2100', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'50960', N'81', N'202012040031', N'BCD-421WTDGVBP', N'B04091327', N'B04091327', N' 压缩机后罩', N'邮件招标', N'M200061', N'工程模', N'3', N'1', N'2021/01/18', N'根据客户要求提供', N'客户', N'19.8000', N'15.6000', N'4.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51650', N'82', N'202011160022', N'48A81FEVS', N'1250691', N'金属支架\RSAG8.038.8387\中性\ROH
', N'电源板支架', N'BID20201111003', N'M200067', N'工程模', N'4', N'1', N'21/01/04', N'根据客户要求提供', N'利浩', N'17.0000', N'9.6000', N'7.4000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51650', N'83', N'202011160023', N'48A81FEVS', N'1250692', N'金属支架\RSAG8.038.8388\黑\ROH
', N' 底座支架', N'BID20201111003', N'M200068', N'工程模', N'5', N'1', N'21/01/04', N'根据客户要求提供', N'利浩', N'34.0000', N'22.8000', N'11.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51658', N'84', N'202011260037', N'干衣机', N'2172102', N'侧板', N'2172102', N'邮件招标', N'M200062', N'工程模', N'4', N'1', N'21/01/04', N'根据客户要求提供', N'客户', N'39.5000', N'32.6000', N'6.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51658', N'85', N'202011260041', N'干衣机', N'2174433', N'后背板', N'2174433', N'邮件招标', N'M200063', N'工程模', N'4', N'1', N'21/01/04', N'根据客户要求提供', N'客户', N'45.0000', N'38.2000', N'6.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51658', N'86', N'202011260013', N'干衣机', N'
2172112', N'内筒前盖', N'2172112', N'邮件招标', N'M200064', N'工程模', N'4', N'1', N'21/01/04', N'根据客户要求提供', N'客户', N'38.0000', N'31.7000', N'6.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51658', N'87', N'202011260017', N'干衣机', N'
2172118', N'内筒后盖', N'2172118', N'邮件招标', N'M200065', N'工程模', N'3', N'1', N'21/01/04', N'根据客户要求提供', N'客户', N'35.0000', N'29.3000', N'5.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51658', N'88', N'202011260020', N'干衣机', N'
2175080', N'法兰盘', N'2175080', N'邮件招标', N'M200066', N'工程模', N'3', N'1', N'21/01/04', N'根据客户要求提供', N'客户', N'3.8000', N'2.8000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51806', N'89', N'202012100029', N'55A71FEVS ', N'1251208 ', N'RSAG8.038.8400\ROH ', N'底座连接支架 主体件', N'BJ20201210002', N'M200069', N'工程模', N'5', N'170000', N'21/01/05', N'根据客户要求提供', N'瑞利杰', N'33.0000', N'10.0000', N'23.0000', N'25.0000', N'组合件（与焊接件组合）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'51806', N'90', N'202012100030', N'55A71FEVS', N'1251208 ', N'RSAG8.038.8400\ROH', N'底座连接支架焊接件', N'BJ20201210002', N'M200070', N'工程模', N'2', N'170000', N'21/01/05', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'0.0000', N'组合件（与主体件件组合）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'91', N'202012170018', N'JC61-06209A', N'JC61-06209A', N'BRACKET-BASE DCF', N'JC61-06209A', N'邮件招标', N'M200071', N'工程模', N'9', N'1', N'待定', N'根据客户要求提供', N'新兴', N'57.0000', N'52.7000', N'4.3000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'92', N'202012170019', N'JC61-07009A', N'JC61-07009A', N'FRAME-BASE', N'JC61-07009A', N'邮件招标', N'M200072', N'工程模', N'9', N'1', N'待定', N'根据客户要求提供', N'新兴', N'52.0000', N'57.5000', N'-5.5000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'93', N'202012170020', N'JC61-06995A', N'JC61-06995A', N'FRAME-FRONT MONO', N'JC61-06995A', N'邮件招标', N'M200073', N'工程模', N'5', N'1', N'待定', N'根据客户要求提供', N'新兴', N'30.0000', N'24.3000', N'5.7000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'94', N'202012170021', N'JC61-04844A', N'JC61-04844A', N'FRAME-FRONT MONO', N'JC61-04844A', N'邮件招标', N'M200074', N'工程模', N'7', N'1', N'待定', N'根据客户要求提供', N'新兴', N'42.0000', N'34.4000', N'7.6000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'95', N'202012170022', N'JC61-04053A', N'
JC61-04053A', N'BRAACKETDUPLEXALIGN', N'JC61-04053A', N'邮件招标', N'M200075', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'新兴', N'11.3000', N'6.4000', N'4.9000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'96', N'202012170023', N'JC70-00555A', N'JC70-00555A', N'ELECTRODE-OPC', N'JC70-00555A', N'邮件招标', N'M200076', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.9000', N'2.4000', N'1.5000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'97', N'202012170024', N'JC63-03581A', N'JC63-03581A', N'SHEILD CAN', N'JC63-03581A', N'邮件招标', N'M200077', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.9000', N'2.9000', N'1.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'98', N'202012170025', N'JC61-04587A/JC61-04590A', N'JC61-04587A/JC61-04590A', N'PLATE-SPRING_BOW', N'JC61-04587A/JC61-04590A', N'邮件招标', N'M200078', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'6.5000', N'3.4000', N'3.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'99', N'202012170026', N'JC61-08154A', N'JC61-08154A', N'SPRING ETC-SWING', N'JC61-08154A', N'邮件招标', N'M200079', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.0000', N'1.6000', N'1.4000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'100', N'202012170027', N'JC61-06621A', N'JC61-06621A', N'PLATE-TOP COLOR', N'JC61-06621A', N'邮件招标', N'M200080', N'工程模', N'8', N'1', N'待定', N'根据客户要求提供', N'新兴', N'30.0000', N'23.0000', N'7.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'52824', N'101', N'202012170028', N'JC61-06622A', N'JC61-06622A', N'PLATE-TOP MONO', N'JC61-06622A', N'邮件招标', N'M200081', N'工程模', N'8', N'1', N'待定', N'根据客户要求提供', N'新兴', N'28.0000', N'25.6000', N'2.4000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1091', N'202012290038', N'3V2FG20380', N'3V2FG20380', N'SPACER THERMOSTAT', N'3V2FG20380', N'邮件招标', N'M200082', N'连续模', N'1', N'1', N'2021/01/13', N'根据客户要求提供', N'客户', N'0.5000', N'0.2300', N'0.2700', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1092', N'202012290037', N'3V2ND25910', N'3V2ND25910', N'SPACER BELT TENSION', N'3V2ND25910', N'邮件招标', N'M200083', N'连续模', N'1', N'1', N'2021/01/13', N'根据客户要求提供', N'客户', N'0.4000', N'0.2300', N'0.1700', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1093', N'202012290009', N'302YJ02050', N'302YJ02050', N'FRAME REAR', N'302YJ02050', N'邮件招标', N'M200084', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'客户', N'2.3000', N'2.4000', N'-0.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1094', N'202012290010', N'302YJ02080', N'302YJ02080', N'STAY REAR LOW', N'302YJ02080', N'邮件招标', N'M200085', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'1.5000', N'1.1000', N'0.4000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1095', N'202012290011', N'302YJ02530', N'302YJ02530', N'PLATE PWB SECURITY', N'302YJ02530', N'邮件招标', N'M200086', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.9000', N'0.7900', N'0.1100', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1096', N'202012290012', N'302YJ03070', N'302YJ03070', N'PLATE CASE WASTE', N'302YJ03070', N'邮件招标', N'M200087', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.4000', N'0.3300', N'0.0700', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1097', N'202012290013', N'302YJ08120', N'302YJ08120', N'PLATE NUT', N'302YJ08120', N'邮件招标', N'M200088', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.2000', N'0.1300', N'0.0700', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1098', N'202012290014', N'302YJ19070', N'302YJ19070', N'SKEW PLATE F', N'302YJ19070', N'邮件招标', N'M200089', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.3600', N'0.3500', N'0.0100', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1099', N'202012290015', N'302YJ19080', N'302YJ19080', N'SKEW PLATE B', N'302YJ19080', N'邮件招标', N'M200090', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.3600', N'0.3300', N'0.0300', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1100', N'202012290016', N'302YJ19190', N'302YJ19190', N'SPRING PLATE MIRROR A2', N'302YJ19190', N'邮件招标', N'M200091', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.5000', N'0.4500', N'0.0500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1101', N'202012290017', N'302YJ19220', N'302YJ19220', N'SPRING PLATE MIRROR C1', N'302YJ19220', N'邮件招标', N'M200092', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.5400', N'0.4900', N'0.0500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1102', N'202012290018', N'302YJ19240', N'302YJ19240', N'SPRING PLATE MIRROR C3', N'302YJ19240', N'邮件招标', N'M200093', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.5400', N'0.4800', N'0.0600', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1103', N'202012290019', N'302YJ19330', N'302YJ19330', N'SPRING PLATE MIRROR BD', N'302YJ19330', N'邮件招标', N'M200094', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.4500', N'0.4000', N'0.0500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1104', N'202012290020', N'302YJ25420', N'302YJ25420', N'PLATE NUT FUSER', N'302YJ25420', N'邮件招标', N'M200095', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.3000', N'0.2100', N'0.0900', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1105', N'202012290021', N'302YJ25620', N'302YJ25620', N'PLATE EARTH PRESS B', N'302YJ25620', N'邮件招标', N'M200096', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.5000', N'0.4200', N'0.0800', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1106', N'202012290022', N'302YJ28110', N'302YJ28110', N'PLATE EXIT', N'302YJ28110', N'邮件招标', N'M200097', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.4000', N'0.3000', N'0.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1107', N'202012290023', N'302Z028110', N'302Z028110', N'PLATE EARTH EXIT', N'302Z028110', N'邮件招标', N'M200098', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.2000', N'0.1500', N'0.0500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1108', N'202012290024', N'302YK17060', N'302YK17060', N'MOUNT MOTOR ISU', N'302YK17060', N'邮件招标', N'M200099', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.8000', N'0.4200', N'0.3800', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1109', N'202012290025', N'302Z205030', N'302Z205030', N'MOUNT OPERATION', N'302Z205030', N'邮件招标', N'M200100', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'客户', N'2.8500', N'3.0000', N'-0.1500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1110', N'202012290026', N'303V002050', N'303V002050', N'STAY BOTTOM', N'303V002050', N'邮件招标', N'M200101', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'1.5000', N'1.3600', N'0.1400', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1111', N'202012290027', N'303V002080', N'303V002080', N'PLATE EARTH RIGHT', N'303V002080', N'邮件招标', N'M200102', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.5000', N'0.5900', N'-0.0900', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1112', N'202012290028', N'303V002090', N'303V002090', N'PLATE EARTH TOP', N'303V002090', N'邮件招标', N'M200103', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.9000', N'0.5300', N'0.3700', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1113', N'202012290029', N'ARACGA605030', N'ARACGA605030', N'GUESSET HINGE TOP L', N'ARACGA605030', N'邮件招标', N'M200104', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.4500', N'0.2500', N'0.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56718', N'1114', N'202012290030', N'302YJ02720', N'302YJ02720', N'PLATE EARTH MOUNT USB', N'302YJ02720', N'邮件招标', N'M200105', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.5000', N'0.4200', N'0.0800', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56719', N'1115', N'202012290047', N'86WR31A', N'1253894', N'金属支架\RSAG8.038.8493\中性\CROH
', N'金属支架', N'BID20201223009', N'M200110', N'工程模', N'4', N'20000', N'2021/01/23', N'根据客户要求提供', N'瑞利杰', N'5.0000', N'5.6000', N'-0.6000', N'4.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56719', N'1116', N'202012290048', N'86WR31A', N'1253911', N'端子板\RSAG8.041.1874\黑\侧\CROH
', N'金属支架', N'BID20201223009', N'M200111', N'工程模', N'5', N'50000', N'2021/01/23', N'根据客户要求提供', N'瑞利杰', N'12.0000', N'10.1000', N'1.9000', N'8.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56739', N'1117', N'202012290053', N'302YJ21340', N'302YJ21340', N'PLATE CLN L', N'302YJ21340', N'邮件招标', N'M200106', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.6000', N'0.5000', N'0.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56739', N'1118', N'202012290056', N'302YJ21350', N'302YJ21350', N'PLATE CLN R', N'302YJ21350', N'邮件招标', N'M200107', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.5500', N'0.4900', N'0.0600', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56739', N'1119', N'202012290057', N'302YJ02180', N'302YJ02180', N'PLATE EARTH SIZE', N'302YJ02180', N'邮件招标', N'M200108', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.7000', N'0.6400', N'0.0600', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'56739', N'1120', N'202012290058', N'302YJ02030', N'302YJ02030', N'FRAME MIDDLE', N'302YJ02030', N'邮件招标', N'M200109', N'工程模', N'6', N'1', N'待定', N'根据客户要求提供', N'客户', N'4.6000', N'2.7500', N'1.8500', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57067', N'1121', N'202012310065', N'SL-M2020', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEFT', N'邮件招标', N'M200112', N'工程模', N'3', N'1', N'0', N'根据客户要求提供', N'起和', N'0.0000', N'14.5000', N'-14.5000', N'0.0000', N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57067', N'1122', N'202012310066', N'SL-M2020', N'JC61-08563A', N'JC61-08563A', N'BRACKET DRIVE-MAIN', N'邮件招标', N'M200113', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'起和', N'0.0000', N'9.3000', N'-9.3000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57067', N'1123', N'202012310067', N'BLUEMOUNTAIN', N'JC61-04003A', N'JC61-04003A', N'BRACKET-MOTOR', N'邮件招标', N'M200114', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'起和', N'0.0000', N'2.7000', N'-2.7000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57067', N'1124', N'202012310068', N'DURAND', N'JC61-02386A', N'JC61-02386A', N'BRACKET-DRIVE DADF', N'邮件招标', N'M200115', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'起和', N'0.0000', N'9.0000', N'-9.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57067', N'1125', N'202012310069', N'CLX-6200FX/XAA', N'JC71-00002A', N'JC71-00002A', N'NPR-EARTH OPC APOLLO', N'邮件招标', N'M200116', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'起和', N'0.0000', N'2.2000', N'-2.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57067', N'1126', N'202012310078', N'BLUEJAY(ML-2160)', N'JC70-00539A', N'JC70-00539A', N'ELECTRODE-OPC', N'邮件招标', N'M200117', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'起和', N'0.0000', N'3.2000', N'-3.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57067', N'1127', N'202012310079', N'WHITNEY-3', N'JC70-00153A', N'JC70-00153A', N'EARTH', N'邮件招标', N'M200118', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'起和', N'0.0000', N'1.6000', N'-1.6000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1128', N'202012310115', N'JC63-03489A', N'JC63-03489A', N'JC63-03489A', N'ELECTRODE-SR', N'邮件招标', N'M210001', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'5.5000', N'-5.5000', N'0.0000', N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1129', N'202012310116', N'JC70-00578A', N'JC70-00578A', N'JC70-00578A', N'ELECTRODE-CHARGE', N'邮件招标', N'M210002', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'3.6000', N'-3.6000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1130', N'202012310117', N'JC61-01188A', N'JC61-01188A', N'JC61-01188A', N'BRACKET-P-COUPLER', N'邮件招标', N'M210003', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'11.6000', N'-11.6000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1131', N'202012310118', N'JC63-01664A', N'JC63-01664A', N'JC63-01664A', N'GROUND-BRUSH', N'邮件招标', N'M210004', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'2.9000', N'-2.9000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1132', N'202012310119', N'JC61-70203A', N'JC61-70203A', N'JC61-70203A', N'SPRING ETC-PLATE TR', N'邮件招标', N'M210005', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'2.1000', N'-2.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1133', N'202012310120', N'JC61-04938A/4939', N'JC61-04938A/4939', N'JC61-04938A/4939', N'HOLDER-BUSH L', N'邮件招标', N'M210006', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'2.6000', N'-2.6000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1134', N'202012310121', N'JC61-03779A', N'JC61-03779A', N'JC61-03779A', N'FRAME', N'邮件招标', N'M210007', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'4.9000', N'-4.9000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1135', N'202012310122', N'JC63-01661A', N'JC63-01661A', N'JC63-01661A', N'GROUND-DADF', N'邮件招标', N'M210008', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'3.2000', N'-3.2000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1136', N'202012310123', N'JC61-03783A', N'JC61-03783A', N'JC61-03783A', N'BRACKET-PR_L', N'邮件招标', N'M210009', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'3.1000', N'-3.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1137', N'202012310124', N'JC63-02617A', N'JC63-02617A', N'JC63-02617A', N'GROUND-HR', N'邮件招标', N'M210010', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'2.1000', N'-2.1000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'57170', N'1138', N'202012310125', N'JC63-03180A', N'JC63-03180A', N'JC63-03180A', N'GROUND-OPC', N'邮件招标', N'M210011', N'连续模', N'1', N'1', N'0', N'根据客户要求提供', N'新兴', N'0.0000', N'2.9000', N'-2.9000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'58396', N'2139', N'202101030037', N'86MR6B  ', N'1254287', N'金属支架\RSAG8.038.8521\中性\ROH', N'金属支架', N'BID20201231002', N'M210012', N'连续模', N'1', N'72000', N'21/01/28', N'根据客户要求提供', N'瑞利杰', N'4.5000', N'2.0000', N'2.5000', N'21.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'58396', N'2140', N'202101030038', N'86MR6B  ', N'1254652', N'金属支架\RSAG8.038.8537\中性\L\ROH
', N'金属支架', N'BID20201231002', N'M210013', N'连续模', N'1', N'72000', N'21/01/28', N'根据客户要求提供', N'瑞利杰', N'6.0000', N'2.4000', N'3.6000', N'5.8000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'58418', N'2141', N'202101030044', N'4J1G ', N'1253856', N'金属支架\RSAG8.038.8492-01\中性\ROH
', N'金属支架', N'BID20201229010', N'L210001', N'连续模', N'1', N'1000', N'2021/01/28', N'根据客户要求提供', N'瑞利杰', N'2.0000', N'0.0000', N'2.0000', N'13.4000', N'此零件为手板件，不制作模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'58418', N'2142', N'202101030045', N'4J1G ', N'1254235', N'金属支架\RSAG8.038.8515-01\中性\ROH', N'金属支架', N'BID20201229010', N'L210002', N'连续模', N'1', N'1000', N'2021/01/28', N'根据客户要求提供', N'瑞利杰', N'2.0000', N'0.0000', N'2.0000', N'13.0000', N'此零件为手板件，不制作模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'58756', N'2143', N'202101050040', N'日本356W玻璃门项目', N'2182387
2182412
2182413', N'B04051374
/B04051375
/B04051376', N'冷藏门体加强铁/冷冻门体加强铁/野菜门体加强铁', N'邮件招标', N'M210014', N'工程模', N'2', N'1', N'2021/01/30', N'根据客户要求提供', N'客户', N'3.6000', N'2.6000', N'1.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'59210', N'2144', N'202101080012', N'中铰链', N'2179942', N'B01081738', N'LX-00030023-001', N'邮件招标', N'M210015', N'工程模', N'5', N'1', N'21/02/15', N'根据客户要求提供', N'客户', N'8.2000', N'5.2000', N'3.0000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'59376', N'2145', N'202101090001', N'86MR6B & 65MR6B', N'1254285', N'金属支架\RSAG8.038.8519\中性\ROH
', N'金属支架', N'BID20210104007', N'M210016', N'工程模', N'2', N'12000', N'2021/02/3', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'4.1000', N'此模具不开模与1254286共模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'59376', N'2146', N'202101090002', N'86MR6B & 65MR6B', N'1254286', N'金属支架\RSAG8.038.8520\中性\ROH
', N'金属支架', N'BID20210104007', N'M210017', N'工程模', N'2', N'24000', N'2021/02/3', N'根据客户要求提供', N'瑞利杰', N'11.0000', N'2.5000', N'8.5000', N'4.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'59377', N'2147', N'202101090004', N'65&75MR6B', N'1254288', N'金属支架\RSAG8.038.8522\中性\ROH
', N'金属支架', N'BID20201231003', N'M210018', N'连续模', N'1', N'66000', N'21/02/03', N'根据客户要求提供', N'瑞利杰', N'9.2000', N'4.3000', N'4.9000', N'1.6000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'59377', N'2148', N'202101090005', N'65&75MR6B', N'1254805', N'端子板\RSAG8.041.1876\黑\侧\ROH
', N'端子板', N'BID20201231003', N'M210019', N'连续模', N'1', N'22000', N'21/02/03', N'根据客户要求提供', N'瑞利杰', N'11.0000', N'5.5000', N'5.5000', N'12.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'61376', N'2149', N'202101210024', N'302YJ24200-01', N'302YJ24200-01', N'302YJ24200-01', N'302YJ24200-01', N'邮件招标', N'M210020', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.0000', N'0.4400', N'-0.4400', N'0.0000', N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'61747', N'2150', N'202101230062', N'手板件', N'11280449', N'11280449', N'支架', N'邮件招标', N'L210003', N'连续模', N'1', N'120', N'21/01/25', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'10.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'62847', N'2151', N'202101290028', N'3V2ND28460_02', N'3V2ND28460_02', N'3V2ND28460_02', N'3V2ND28460_02', N'邮件招标', N'M210021', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'客户', N'0.0000', N'0.6000', N'-0.6000', N'0.0000', N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'63525', N'2152', N'202102020003', N'75U9GAAT ', N'1256757', N'RSAG8.038.8571\中性\ROH
', N'金属支架', N'BID20210113001', N'L210004', N'连续模', N'1', N'3000', N'根据排程', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'18.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'64764', N'2153', N'202102090010', N'D100KB', N'1257588', N'金属支架\RSAG8.038.8583\黑\ROH
', N'金属支架', N'BID20210205003', N'M210022', N'连续模', N'1', N'20000', N'21/03/15', N'根据客户要求提供', N'瑞利杰', N'6.5000', N'2.6000', N'3.9000', N'2.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'67284', N'2154', N'202103050031', N'MNSG20', N'MNSG20', N'MNSG20', N'MNSG20/F+111', N'无招标自制', N'M210023', N'连续模', N'1', N'1', N'D+20', N'0', N'瑞利杰', N'0.0000', N'6.8000', N'-6.8000', N'2.2310', N'内部新开模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'67284', N'2155', N'202103050032', N'MNSG25', N'MNSG25', N'MNSG25', N'MNSG25/F+111', N'无招标自制', N'M210024', N'连续模', N'1', N'1', N'D+20', N'0', N'瑞利杰', N'0.0000', N'8.5000', N'-8.5000', N'2.6690', N'内部新开模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'67284', N'2156', N'202103050033', N'MNSG30', N'MNSG30', N'MNSG30', N'MNSG30/F+111', N'无招标自制', N'M210025', N'连续模', N'1', N'1', N'D+20', N'0', N'瑞利杰', N'0.0000', N'10.0000', N'-10.0000', N'3.0000', N'内部新开模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'67284', N'2157', N'202103050034', N'MNSG40', N'MNSG40', N'MNSG40', N'MNSG40/F+111', N'无招标自制', N'M210026', N'连续模', N'1', N'1', N'D+20', N'0', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', N'4.0820', N'内部新开模具
成本待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'68639', N'2158', N'202103130003', N'干衣机', N'2190155', N'辅热壳体', N'LX-00031152-003', N'邮件招标', N'M210027', N'工程模', N'6', N'1', N'2021.03.30', N'根据客户要求提供', N'客户', N'14.0000', N'11.2000', N'2.8000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'68639', N'2159', N'202103130004', N'干衣机', N'2190154', N'辅热保护罩', N'LX-00031152-004', N'邮件招标', N'M210028', N'工程模', N'5', N'1', N'2021.03.30', N'根据客户要求提供', N'客户', N'11.0000', N'10.1000', N'0.9000', N'0.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70474', N'2160', N'202103200012', N'RNB Φ5 SUS SENSOR _ 2 DIES', N'RNB Φ5 SUS SENSOR _ 2 DIES', N'治具', N'治具', N'邮件招标', N'L210005', N'连续模', N'1', N'4', N'21/03/29', N'根据客户要求提供', N'客户', N'0.4000', N'0.0000', N'0.4000', NULL, N'未出图设计无法核算成本')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70474', N'2161', N'202103200015', N'RNB Φ5.8 SUS SENSOR _ 2 DIES', N'RNB Φ5.8 SUS SENSOR _ 2 DIES', N'治具', N'治具', N'邮件招标', N'L210006', N'连续模', N'1', N'2', N'21/03/29', N'根据客户要求提供', N'客户', N'0.2000', N'0.0000', N'0.2000', NULL, N'未出图设计无法核算成本')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70474', N'2162', N'202103200016', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管', N'治具', N'治具', N'邮件招标', N'L210007', N'连续模', N'1', N'1', N'21/03/29', N'根据客户要求提供', N'客户', N'0.1600', N'0.0000', N'0.1600', NULL, N'未出图设计无法核算成本')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70474', N'2163', N'202103200017', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管', N'治具', N'治具', N'邮件招标', N'L210008', N'连续模', N'1', N'1', N'21/03/29', N'根据客户要求提供', N'客户', N'0.1600', N'0.0000', N'0.1600', NULL, N'未出图设计无法核算成本')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70644', N'2164', N'202103240036', N'700钣金11组', N'11-115-B01081742-001+002-R1+R2ZYSJL-0320', N'2195494
2195497', N'左右上铰链', N'邮件招标', N'M210029', N'工程模', N'4', N'1', N'D+35', N'根据客户要求提供', N'客户', N'7.8000', N'4.4000', N'3.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70644', N'2165', N'202103240037', N'700钣金11组', N'11-116-B04111475-DJZCZ-0220', N'2196330', N'底脚支撑座', N'邮件招标', N'M210030', N'工程模', N'4', N'1', N'D+35', N'根据客户要求提供', N'客户', N'6.5000', N'4.2000', N'2.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70644', N'2166', N'202103240038', N'700钣金11组', N'11-117-B09022855-001+002-R1+R2MXWK-0320', N'2195589
2195594', N'门钣金止挡', N'邮件招标', N'M210031', N'工程模', N'4', N'1', N'D+35', N'根据客户要求提供', N'客户', N'3.0000', N'3.2000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70644', N'2167', N'202103240039', N'700钣金11组', N'11-118-B04081321-SJLJQT-0320', N'2195620', N'上铰链加强铁', N'邮件招标', N'M210032', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'客户', N'2.9000', N'1.8000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70644', N'2168', N'202103240040', N'700钣金11组', N'11-119-B04051380+menJQT+0320', N'2196337', N'冷冻门加强铁', N'邮件招标', N'M210033', N'工程模', N'3', N'1', N'D+35', N'根据客户要求提供', N'客户', N'6.9000', N'6.2000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70644', N'2169', N'202103240041', N'700钣金11组', N'11-120-B04301403-001-002-LJG-0311', N'2195813
20195815', N'连接杆左右', N'邮件招标', N'M210034', N'工程模', N'4', N'1', N'D+35', N'根据客户要求提供', N'客户', N'5.9000', N'5.5000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'70644', N'2170', N'202103240042', N'700钣金11组', N'11-121-B04111385-gdb-0320', N'2088040', N'固定板', N'邮件招标', N'M210035', N'工程模', N'3', N'1', N'D+35', N'根据客户要求提供', N'客户', N'2.8000', N'2.0500', N'0.7500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'72890', N'2171', N'202104080006', N'KWSG30+111', N'KWSG30+111', N'KWSG30+111', N'KWSG30+111', N'无招标自制', N'M210045', N'连续模', N'1', N'1', N'D+20', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.3000', N'-1.3000', N'2.6000', N'内部新开模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'72921', N'2172', N'202104080026', N'6QN35-00024 ', N'6QN35-00024 -1-2-_stp', N'6QN35-0002', N'6QN35-0002', N'邮件招标', N'M210046', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'3.2300', N'1.9851', N'1.2449', N'0.7500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'72921', N'2173', N'202104080027', N'6QN35-00025', N'6QN35-00025 -1-2-', N'6QN35-00025', N'6QN35-00025', N'邮件招标', N'M210047', N'工程模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'2.6000', N'1.4048', N'1.1952', N'0.5600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'72921', N'2174', N'202104080028', N'6QQ02-00001', N'6QQ02-00001', N'6QQ02-00001', N'6QQ02-00001', N'邮件招标', N'M210048', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'3.4000', N'1.8400', N'1.5600', N'0.5700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'72921', N'2175', N'202104080029', N'6QQ02-00002 ', N'6QQ02-00002 ', N'6QQ02-00002 ', N'6QQ02-00002 ', N'邮件招标', N'M210049', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'2.7600', N'1.5040', N'1.2560', N'0.9100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2176', N'202104060060', N'HQ507', N'C02034024', N'内装饰罩', N'_neizhuangshizhao_210330_x_t', N'邮件招标', N'M210036', N'工程模', N'4', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'19.6000', N'22.0500', N'-2.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2177', N'202104060061', N'HQ507', N'C02064039', N'支架（灯）', N'ZhiJia', N'邮件招标', N'M210037', N'连续模', N'1', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'3.0000', N'3.4000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2178', N'202104090016', N'HQ507', N'C02016009', N'支架 上面板', N'ZhiJia', N'邮件招标', N'M210038', N'连续模', N'1', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'3.0000', N'0.0000', N'3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2179', N'202104090015', N'HQ507', N'C02064036
C02064037', N'支架（开合面板-左/右）', N'zhijia_zuo/you_210330_x_t', N'邮件招标', N'M210039', N'连续模', N'1', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'3.0000', N'3.8200', N'-0.8200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2180', N'202104060065', N'HQ507', N'C02041024', N'油网', N'youwang_210330_x_t', N'邮件招标', N'M210040', N'工程模', N'6', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'20.2000', N'23.3000', N'-3.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2181', N'202104060066', N'HQ507', N'C02016010', N'导烟板', N'_daoyouban_210330_x_t', N'邮件招标', N'M210041', N'工程模', N'3', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'9.3000', N'10.2000', N'-0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2182', N'202104060057', N'HQ507', N'C02157005', N'降噪板（前）', N'_jiangzaoban_210330_x_t', N'邮件招标', N'M210042', N'工程模', N'3', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'6.2700', N'8.7000', N'-2.4300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2183', N'202104060058', N'HQ507', N'C02143009', N'电器盒', N'_dianqihe_210330_x_t', N'邮件招标', N'M210043', N'工程模', N'4', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'7.5200', N'8.4000', N'-0.8800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'73128', N'2184', N'202104060059', N'HQ507', N'C02112019', N'衬板（上面板）', N'_chenban_shang_210330_x_t', N'邮件招标', N'M210044', N'工程模', N'3', N'1', N'21/05/10', N'根据客户要求提供', N'客户', N'8.0000', N'9.0000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2185', N'202104120112', N'RDN22041', N'RDN22041 ', N'BKT Y PILLAR MP2', N'BKT Y PILLAR MP2', N'邮件招标', N'M210050', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'1.9000', N'1.2000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2186', N'202104120113', N'RDN22026 ', N'RDN22026 ', N'BKT Y HOME MP2', N'BKT Y HOME MP2', N'邮件招标', N'M210051', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'2.2000', N'1.7000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2187', N'202104120119', N'RDN22034 ', N'RDN22034 ', N'BKT HOLDER Y MOTOR 56 MP2', N'BKT HOLDER Y MOTOR 56 MP2', N'邮件招标', N'M210052', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'2.2000', N'2.6000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2188', N'202104120078', N'RDN24163 ', N'RDN24163 ', N'NOZZLE BUSHING BKT', N'NOZZLE BUSHING BKT', N'邮件招标', N'M210053', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'1.9000', N'1.4500', N'0.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2189', N'202104120080', N'RDN22092', N'RDN22092', N'Z_MOTOR_BKT', N'Z_MOTOR_BKT', N'邮件招标', N'M210054', N'工程模', N'2', N'1', N'21/0517', N'21', N'瑞利杰', N'5.0000', N'3.8000', N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2190', N'202104120082', N'RDN22101', N'RDN22101', N'BED_FRAME', N'BED_FRAME', N'邮件招标', N'M210055', N'工程模', N'9', N'1', N'21/0517', N'21', N'瑞利杰', N'20.5000', N'15.5000', N'5.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2191', N'202104120083', N'RDN22126', N'RDN22126', N'BED_BKT_REAR', N'BED_BKT_REAR', N'邮件招标', N'M210056', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'4.7000', N'3.4000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2192', N'202104120093', N'RDN21114', N'RDN21114', N'FRAME:REAR:LOWER', N'FRAME:REAR:LOWER', N'邮件招标', N'M210057', N'连续模', N'4', N'1', N'21/0517', N'21', N'瑞利杰', N'34.5000', N'28.6000', N'5.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2193', N'202104120101', N'RDN21162', N'RDN21162', N'FRAME:SUPPORT:TOP', N'FRAME:SUPPORT:TOP', N'邮件招标', N'M210058', N'工程模', N'3', N'1', N'21/0517', N'21', N'瑞利杰', N'6.0000', N'4.6000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2194', N'202104120102', N'RDN21164', N'RDN21164', N'BKT:MAIN FAN', N'BKT:MAIN FAN', N'邮件招标', N'M210059', N'工程模', N'2', N'1', N'21/0517', N'21', N'瑞利杰', N'8.5000', N'5.9000', N'2.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2195', N'202104120103', N'RDN21301', N'RDN21301', N'BKT:FAN:PSU', N'BKT:FAN:PSU', N'邮件招标', N'M210060', N'工程模', N'2', N'1', N'21/0517', N'21', N'瑞利杰', N'8.2000', N'6.8000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2196', N'202104120107', N'RDN21805', N'RDN21805', N'CLIP BELLOWS', N'CLIP BELLOWS', N'邮件招标', N'M210061', N'工程模', N'2', N'1', N'21/0517', N'21', N'瑞利杰', N'11.5000', N'11.2000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2197', N'202103240120', N'RDN24685', N'RDN24685', N'BKT PRE EXTRUDER MOTOR', N'BKT PRE EXTRUDER MOTOR', N'邮件招标', N'M210062', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'1.9000', N'1.0000', N'0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2198', N'202103240121', N'RDN24693', N'RDN24693', N'BKT COVER BALL', N'BKT COVER BALL', N'邮件招标', N'M210063', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'2.0000', N'2.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2199', N'202104120111', N'RDN22013 ', N'RDN22013 ', N'BKT X MOTOR MP2', N'BKT X MOTOR MP2', N'邮件招标', N'M210064', N'连续模', N'1', N'1', N'21/0517', N'21', N'瑞利杰', N'2.9000', N'2.5000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2200', N'202104120114', N'RDN22044 ', N'RDN22044 ', N'BKT HOLDER PULLEY MP2', N'BKT HOLDER PULLEY MP2', N'邮件招标', N'M210065', N'工程模', N'2', N'1', N'21/0517', N'21', N'瑞利杰', N'2.0000', N'1.9000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2201', N'202104120118', N'RDN22046 ', N'RDN22046 ', N'BKT HOLDER PULLEY Y MP2', N'BKT HOLDER PULLEY Y MP2', N'邮件招标', N'M210066', N'工程模', N'2', N'1', N'21/0517', N'21', N'瑞利杰', N'2.5000', N'2.7000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74322', N'2202', N'202104120122', N'RDN22056', N'RDN22056 ', N'BKT TENSION Y DRIVE BELT', N'BKT TENSION Y DRIVE BELT', N'邮件招标', N'M210067', N'工程模', N'2', N'1', N'21/0517', N'21', N'瑞利杰', N'2.5000', N'2.3000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'74633', N'2203', N'202104070007', N'518WK门壳', N'
1868657
1917747', N'518WK门壳', N'LX-00031734 B04101528/B04102649', N'邮件招标', N'M210068', N'工程模', N'4', N'1', N'D+45', N'根据客户要求提供', N'客户', N'56.8000', N'62.1000', N'-5.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'76894', N'2204', N'202104270008', N'700钣金容声3组', N'
2200051', N'层架前卡条', N'LX-00032690-043', N'邮件招标', N'M210069', N'工程模', N'4', N'1', N'21/05/30', N'根据客户要求提供', N'客户', N'11.8000', N'10.0000', N'1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'76894', N'2205', N'202104270009', N'700钣金容声3组', N'221877', N'速冷盘', N'LX-00032690-002', N'邮件招标', N'M210070', N'工程模', N'4', N'1', N'21/05/30', N'根据客户要求提供', N'客户', N'10.5000', N'10.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'76894', N'2206', N'202104270010', N'700钣金容声3组', N'2201960', N'风道杀菌进度结构条（铝合金）', N'LX-00032690-039', N'邮件招标', N'M210071', N'工程模', N'7', N'1', N'21/05/30', N'根据客户要求提供', N'客户', N'9.0000', N'11.4000', N'-2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'77229', N'2207', N'202104300077', N'干衣机', N'干衣机', N'弹片模具', N'弹片模具', N'邮件招标', N'M210072', N'连续模', N'1', N'1', N'21/05/19', N'根据客户要求提供', N'瑞利杰', N'7.0000', N'5.8000', N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'80924', N'2208', N'202105270008', N'5QJ90-40156', N'5QJ90-40156', N'GROUND-HV T2', N'5QJ90-40156', N'邮件招标', N'M210073', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'2.8500', N'-2.8500', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'81262', N'2209', N'202105280046', N'RDN21322', N'RDN21322', N'BRACKET_INTERLOCK SW', N'RDN21322', N'邮件招标', N'M210074', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'3.6000', N'2.4600', N'1.1400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'81262', N'2210', N'202105280047', N'RDN21325', N'RDN21325', N'COVER_REAR_BOTTOM', N'RDN21325', N'邮件招标', N'M210075', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'2.0000', N'1.2000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'81262', N'2211', N'202105280048', N'RDN23225', N'RDN23225', N'BKT_WINDOW HOLDER_DOOR', N'RDN23225', N'邮件招标', N'M210076', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'2.6000', N'1.7000', N'0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'81262', N'2212', N'202105280049', N'RDN23233', N'RDN23233', N'BKT_HINGE_LOWER_DOOR', N'RDN23233', N'邮件招标', N'M210077', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'4.2000', N'2.7000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'81262', N'2213', N'202105280050', N'RDN23113', N'RDN23113', N'BKT 2 OP', N'RDN23113', N'邮件招标', N'M210078', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'5.6000', N'3.9000', N'1.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'81262', N'2214', N'202105280051', N'RDN23143', N'RDN23143', N'BKT SIDE COVER', N'RDN23143', N'邮件招标', N'M210079', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'5.6000', N'3.7000', N'1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2215', N'202106100031', N'JC61-03711A', N'JC61-03711A', N'PLATE-EARTH OPC', N'JC61-03711A', N'邮件招标', N'M210080', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.6000', N'2.1000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2216', N'202106100032', N'JC63-03484A', N'JC63-03484A', N'ELECTRODE-DR BLADE', N'JC63-03484A', N'邮件招标', N'M210081', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'5.3000', N'2.8000', N'2.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2217', N'202106100033', N'JC61-05668A', N'JC61-05668A', N'FRAME-BASE FRONT', N'JC61-05668A', N'邮件招标', N'M210082', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'8.5000', N'8.9000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2218', N'202106100034', N'JC61-05671A', N'JC61-05671A
', N'FRAME-BASE_LSU', N'JC61-05671A', N'邮件招标', N'M210083', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'新兴', N'21.0000', N'18.6000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2219', N'202106100035', N'JC61-05672A', N'JC61-05672A', N'FRAME-BASE_PICK_UP', N'JC61-05672A', N'邮件招标', N'M210084', N'工程模', N'2', N'1', N'待定', N'根据客户要求提供', N'新兴', N'17.5000', N'11.6000', N'5.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2220', N'202106100036', N'JC70-00590A', N'JC70-00590A', N'ELECTRODE-DR', N'JC70-00590A', N'邮件招标', N'M210085', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'6.0000', N'3.2000', N'2.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2221', N'202106100037', N'JC70-00591A', N'JC70-00591A', N'ELECTRODE-CR', N'JC70-00591A', N'邮件招标', N'M210086', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'6.0000', N'3.9000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2222', N'202106100038', N'JC70-00592A', N'JC70-00592A', N'ELECTRODE-SR', N'JC70-00592A', N'邮件招标', N'M210087', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'4.0000', N'4.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'83303', N'2223', N'202106100039', N'JC70-00593A', N'JC70-00593A', N'ELECTRODE-BLADE', N'JC70-00593A', N'邮件招标', N'M210088', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'瑞利杰', N'6.0000', N'2.0000', N'4.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'84410', N'2224', N'202106170025', N'PECO Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管', N'PECO Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管', N'Φ6.4毛细管', N'Φ6.4毛细管', N'邮件招标', N'L210009', N'连续模', N'1', N'1套', N'21/06/26', N'1套', N'客户', N'0.1600', N'0.1400', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'84410', N'2225', N'202106170026', N'PECO Φ6.4 SUS SENSOR _ 4 DIES _ 注入口', N'PECO Φ6.4 SUS SENSOR _ 4 DIES _ 注入口', N'Φ6.4注入口', N'Φ6.4注入口', N'邮件招标', N'L210010', N'连续模', N'1', N'1套', N'21/06/26', N'1套', N'客户', N'0.1600', N'0.1400', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'84410', N'2226', N'202106170024', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管', N'Φ9.5毛细管', N'Φ9.5毛细管', N'邮件招标', N'L210011', N'连续模', N'1', N'1套', N'21/06/26', N'1套', N'客户', N'0.1600', N'0.1400', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'85354', N'2227', N'202106230027', N'脱料板', N'04980', N'04980脱料板', N'脱料板', N'邮件招标', N'L210012', N'连续模', N'1', N'1', N'21/07/10', N'1', N'客户', N'0.5000', N'0.1700', N'0.3300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'85354', N'2228', N'202106230028', N'脱料板', N'06275A', N'06275A脱料板', N'脱料板', N'邮件招标', N'L210013', N'连续模', N'1', N'1', N'21/07/10', N'1', N'客户', N'1.1500', N'0.4000', N'0.7500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'85354', N'2229', N'202106230026', N'脱料板', N'JC66-03318A', N'JC66-03318A脱料板', N'脱料板', N'邮件招标', N'L210014', N'连续模', N'1', N'1', N'21/07/03', N'1', N'客户', N'1.3500', N'0.6300', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'88959', N'2230', N'202107130074', N'壁挂支架', N'1209657', N'金属支架\RSAG8.038.7112\中性\ROH', N'金属支架', N'内部开模', N'M210089', N'连续模', N'1', N'1', N'根据要求提供', N'根据要求提供', N'瑞利杰', N'0.0000', N'6.6000', N'-6.6000', NULL, N'新开自制
免费
1209657与1212664共模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'88959', N'2231', N'202107130075', N'HZ65E3D', N'1212664', N'金属支架\RSAG8.038.7191\中性\ROH', N'金属支架', N'内部开模', N'M210090', N'连续模', N'1', N'1', N'根据要求提供', N'根据要求提供', N'瑞利杰', N'0.0000', N'6.6000', N'-6.6000', NULL, N'新开自制
免费
1209657与1212664共模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'91627', N'2232', N'202107280038', N'LX-00034221-001', N'1981619', N'上铰链加强铁', N'上铰链加强铁', N'邮件招标', N'M210091', N'连续模', N'1', N'1', N'21/8/28', N'根据客户要求提供', N'客户', N'3.4000', N'2.1000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'92280', N'2233', N'202107310067', N'治具', N'DEXEN  Φ7.94 CU SENSOR _ 4 DIES _ 毛细管_16型', N'治具', N'治具', N'邮件招标', N'L210015', N'连续模', N'1', N'1', N'21/08/10', N'根据客户要求提供', N'客户', N'0.1500', N'0.1300', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'92280', N'2234', N'202107310069', N'治具', N'DEXEN  Φ7.94 CU SENSOR _ 4 DIES _ 注入口_16型', N'治具', N'治具', N'邮件招标', N'L210016', N'连续模', N'1', N'1', N'21/08/10', N'根据客户要求提供', N'客户', N'0.1500', N'0.1300', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'92280', N'2235', N'202107310072', N'治具', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'治具', N'邮件招标', N'L210017', N'连续模', N'1', N'1', N'21/08/10', N'根据客户要求提供', N'客户', N'0.1600', N'0.1300', N'0.0300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'92280', N'2236', N'202107310073', N'治具', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'治具', N'邮件招标', N'L210018', N'连续模', N'1', N'1', N'21/08/10', N'根据客户要求提供', N'客户', N'0.1600', N'0.1300', N'0.0300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'92280', N'2237', N'202107310070', N'治具', N'PECO Φ7.92 Cu SENSOR _ 4 DIES _ 毛细管_16型', N'治具', N'治具', N'邮件招标', N'L210019', N'连续模', N'1', N'1', N'21/08/10', N'根据客户要求提供', N'客户', N'0.1500', N'0.1300', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'92280', N'2238', N'202107310071', N'治具', N'PECO Φ7.92 Cu SENSOR _ 4 DIES _ 注入口_16型', N'治具', N'治具', N'邮件招标', N'L210020', N'连续模', N'1', N'1', N'21/08/10', N'根据客户要求提供', N'客户', N'0.1500', N'0.1300', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'95528', N'2239', N'202108110001', N'LX-00034468-007', N'2215931', N'B05292187', N'门边框', N'邮件招标', N'M210092', N'工程模', N'4', N'1', N'21/09/07', N'根据客户要求提供', N'客户', N'11.8000', N'8.2000', N'3.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'95532', N'2240', N'202108110003', N'SC-700', N'2224080', N'LX-00034459-001', N'风扇电机支架L04201422', N'邮件招标', N'M210093', N'工程模', N'3', N'1', N'收到最终图纸后35天', N'根据客户要求提供', N'客户', N'4.2000', N'2.8000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'95532', N'2241', N'202108110004', N'SC-700', N'2223406', N'LX-00034459-002', N'冷凝器风道挡板L05050392', N'邮件招标', N'M210094', N'工程模', N'3', N'1', N'收到最终图纸后35天', N'根据客户要求提供', N'客户', N'7.3000', N'7.1000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'95538', N'2242', N'202108110007', N'BCD-275W', N'1525321', N'LX-00034620-001', N'中铰链部件B01081138', N'邮件招标', N'M210095', N'工程模', N'6', N'1', N'21/09/16', N'根据客户要求提供', N'客户', N'9.2000', N'7.2000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'96624', N'2243', N'202108170013', N'海尔58寸背板', N'58寸背板', N'海尔58寸背板', N'海尔58寸背板', N'邮件招标', N'M210096', N'工程模', N'7', N'1', N'2021-9-22', N'根据客户要求提供', N'客户', N'120.0000', N'119.5000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97215', N'2244', N'202108200022', N'BCD-628', N'2219195', N'LX-00034600-001', N'拉手新开模', N'邮件招标', N'M210097', N'工程模', N'2', N'1', N'21/09/24', N'根据客户要求提供', N'客户', N'6.0000', N'3.1000', N'2.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97215', N'2245', N'202108200023', N'BCD-628', N'2202194', N'LX-00034600-011', N'屉装饰块新开模', N'邮件招标', N'M210098', N'连续模', N'1', N'1', N'21/09/24', N'根据客户要求提供', N'客户', N'2.0000', N'1.2000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97215', N'2246', N'202108200024', N'BCD-628', N'2225918', N'LX-00034600-012', N'抽屉装饰块新开模2', N'邮件招标', N'M210099', N'连续模', N'1', N'1', N'21/09/24', N'根据客户要求提供', N'客户', N'2.0000', N'1.4000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97429', N'2247', N'202108200056', N'BCD-422/454/456/409W', N'1970663', N'LX-00033796-009
B01081061', N'上铰链部件', N'邮件招标', N'M210100', N'工程模', N'4', N'1', N'21/10/2', N'根据客户要求提供', N'客户', N'4.3000', N'4.4000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97429', N'2248', N'202108200057', N'BCD-422/454/456/409W', N'1970676', N'LX-00033796-010
B01081061-002', N'上铰链部件', N'邮件招标', N'M210101', N'工程模', N'4', N'1', N'21/10/2', N'根据客户要求提供', N'客户', N'4.3000', N'4.4000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97429', N'2249', N'202108200058', N'BCD-422/454/456/409W', N'1970674', N'LX-00033796-016
B01041680', N'中前梁部件', N'邮件招标', N'M210102', N'工程模', N'11', N'1', N'21/10/2', N'根据客户要求提供', N'客户', N'19.5000', N'20.6000', N'-1.1000', NULL, N'A: 7工程
B：4工程')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97429', N'2250', N'202108200060', N'BCD-457W', N'1970663', N'LX-00033796-013
B04041368', N'箱底顶板', N'邮件招标', N'M210103', N'工程模', N'2', N'1', N'21/10/7', N'根据客户要求提供', N'客户', N'6.0000', N'5.6000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97429', N'2251', N'202108200061', N'BCD-457W', N'1970676', N'LX-00033796-014
B04091304', N'压机后罩', N'邮件招标', N'M210104', N'工程模', N'4', N'1', N'21/10/7', N'根据客户要求提供', N'客户', N'19.6000', N'14.5000', N'5.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97429', N'2252', N'202108200062', N'BCD-457W', N'1970674', N'LX-00033796-015
B01091324', N'压机托板', N'邮件招标', N'M210105', N'工程模', N'6', N'1', N'21/10/7', N'根据客户要求提供', N'客户', N'14.5000', N'19.6000', N'-5.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'97636', N'2253', N'202108230016', N'80L9F', N'303427-0120', N'RSAG6.150.1538', N'支架组件 ', N'邮件招标', N'系统生成', N'工程模', N'4', N'1', N'21/9/12', N'根据客户要求提供', N'瑞利杰', N'4.5000', N'3.2000', N'1.3000', N'10.1500', N'在277090-0120（支架组件\rsag6_150_1504）上派生
P1工程新制
P2/P3/P4设变')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2254', N'202109010039', N'JC70-00539A', N'JC70-00539A', N'ELECTRODE-OPC', N'JC70-00539A', N'邮件招标', N'M210106', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'起和', N'3.5000', N'3.2000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2255', N'202109010040', N'JC61-00931A', N'JC61-00931A', N'BRACKET-P-PULLEY', N'JC61-00931A', N'邮件招标', N'M210107', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'起和', N'3.0000', N'2.0000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2256', N'202109010041', N'JC63-03492A', N'JC63-03492A', N'ELECTRODE-GROUND

', N'JC63-03492A', N'邮件招标', N'M210108', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.0000', N'1.8600', N'1.1400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2258', N'202109010043', N'JC61-06170A', N'JC61-06170A

', N'BRACKET-CCD', N'JC61-06170A', N'邮件招标', N'M210110', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'7.5000', N'3.7000', N'3.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2259', N'202109010044', N'JC70-00579A', N'JC70-00579A', N'ELECTRODE-DR', N'JC70-00579A', N'邮件招标', N'M210111', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'5.7000', N'3.6000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2260', N'202109010052', N'JC61-05374A', N'JC61-05374A', N'PLATE-GROUND-FEED', N'JC61-05374A', N'邮件招标', N'M210112', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'6.8000', N'2.5000', N'4.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2261', N'202109010045', N'JC61-04773A', N'JC61-04773A', N'PLATE-TOP EXIT', N'JC61-04773A', N'邮件招标', N'M210113', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'28.0000', N'14.2000', N'13.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2262', N'202109010046', N'JC70-00578A', N'JC70-00578A', N'ELECTRODE-CHARGE', N'JC70-00578A', N'邮件招标', N'M210114', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'5.2000', N'3.6000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2263', N'202109010047', N'JC63-02625A', N'JC63-02625A', N'GROUND SAW', N'JC63-02625A', N'邮件招标', N'M210115', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.8000', N'2.2000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2264', N'202109010048', N'JC61-04585A', N'JC61-04585A', N'PLATE-SLIT', N'JC61-04585A', N'邮件招标', N'M210116', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'3.5000', N'1.4500', N'2.0500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2265', N'202109010049', N'JC61-05666A', N'JC61-05666A', N'PLATE-GROUND_OPC', N'JC61-05666A', N'邮件招标', N'M210117', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'2.4000', N'1.5300', N'0.8700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2266', N'202109010050', N'JC63-05302A', N'JC63-05302A', N'SHIELD-CONTROLLER

', N'JC63-05302A', N'邮件招标', N'M210118', N'连续模', N'1', N'1', N'待定', N'根据客户要求提供', N'新兴', N'13.5000', N'10.3000', N'3.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'99504', N'2267', N'202109010051', N'JC61-05664A', N'JC61-05664A', N'FRAME BASE LEFT', N'JC61-05664A', N'邮件招标', N'M210119', N'工程模', N'4', N'1', N'待定', N'根据客户要求提供', N'新兴', N'36.5000', N'23.5500', N'12.9500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2268', N'202109040048', N'SGM-E2LB -2', N'BQA63230/ 87631', N'BQA63230/ 87631', N'BQA63230/ 87631', N'邮件招标', N'M210120', N'工程模', N'5', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'20.7920', N'19.4000', N'1.3920', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2269', N'202109040049', N'SGM-E2LB -2', N'BQA87636/       63256', N'BQA87636/       63256', N'BQA87636/       63256', N'邮件招标', N'M210121', N'连续模', N'1', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'10.8000', N'10.0000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2270', N'202109040050', N'SGM-E2LB -2', N'BPC02991/04176', N'BPC02991/04176', N'BPC02991/04176', N'邮件招标', N'M210122', N'工程模', N'4', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'24.6340', N'23.8000', N'0.8340', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2271', N'202109040051', N'SGM-E2LB -2', N'BPC03792/04186', N'BPC03792/04186', N'BPC03792/04186', N'邮件招标', N'M210123', N'工程模', N'4', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'8.2490', N'7.3000', N'0.9490', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2272', N'202109040052', N'SGM-E2LB -2', N'BPC04106/04262', N'
BPC04106/04262
', N'BPC04106/04262', N'邮件招标', N'M210124', N'连续模', N'1', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'5.9890', N'5.3000', N'0.6890', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2273', N'202109040053', N'SGM-E2LB -2', N'BNS99209', N'BNS99209', N'BNS99209', N'邮件招标', N'M210125', N'工程模', N'4', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'6.6670', N'5.9000', N'0.7670', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2274', N'202109040054', N'SGM-E2LB -2', N'BNS99266', N'BNS99266', N'BNS99266', N'邮件招标', N'M210126', N'工程模', N'4', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'6.2150', N'5.5000', N'0.7150', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2275', N'202109040055', N'SGM-E2LB -2', N'BQA73292/73348', N'BQA73292/73348', N'BQA73292/73348', N'邮件招标', N'M210127', N'连续模', N'1', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'11.3540', N'11.0000', N'0.3540', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2276', N'202109040056', N'SGM-E2LB -2', N'BQA74842/74843', N'BQA74842/74843', N'BQA74842/74843', N'邮件招标', N'M210128', N'连续模', N'1', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'10.8000', N'10.0000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2277', N'202109040057', N'SGM-E2LB -2', N'BQA76430/76448', N'BQA76430/76448', N'BQA76430/76448', N'邮件招标', N'M210129', N'连续模', N'1', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'10.1700', N'9.0000', N'1.1700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2278', N'202109040058', N'SGM-E2LB -2', N'BQA74466/74155', N'BQA74466/74155', N'BQA74466/74155', N'邮件招标', N'M210130', N'连续模', N'1', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'12.3300', N'11.0000', N'1.3300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100220', N'2279', N'202109040059', N'C1TL-EWO', N'bob62699', N'bob62699', N'bob62699', N'邮件招标', N'M210131', N'工程模', N'2', N'1', N'2021/11/10', N'根据客户要求提供', N'客户', N'5.0000', N'0.0000', N'5.0000', NULL, N'此模具追加
成本未核算')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100585', N'2280', NULL, N'518改模', N'2097886', N'LX-00034642-001', N'底部右墙板', NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, N'待定', N'4.9000', NULL, N'4.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100585', N'2281', NULL, N'518改模', N'2097888', N'LX-00034642-001', NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, N'6.0000', NULL, N'6.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'100585', N'2282', NULL, N'518改模', N'2157977', N'LX-00034642-001', NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, N'1.0000', NULL, N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'101033', N'2283', N'202109090011', N'BD-247', N'2228903', N'L04111874LX-00034793-001', N'衬板-钣金新开模', N'邮件招标', N'M210132', N'连续模', N'1', N'1', N'21/10/15', N'根据客户要求提供', N'客户', N'2.3000', N'0.9000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'105939', N'2284', N'202110090030', N'65A82FEVS', N'1270696', N'RSAG8.038.8843\ROH
', N'底座连接支架', N'BID20210930001', N'M210133', N'工程模', N'2', N'16000', N'2021/10/29', N'根据客户要求提供', N'瑞利杰', N'9.5000', N'9.5000', N'0.0000', N'9.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'106610', N'2285', N'202110130030', N'JC61-03784A', N'JC61-03784A', N'BRACKET-PR_R', N'JC61-03784A', N'邮件招标', N'M210134', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'4.4000', N'2.7000', N'1.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'106610', N'2286', N'202110130031', N'JC61-04438A', N'JC61-04438A', N'PLATE-IDLE-HOLDER', N'JC61-04438A', N'邮件招标', N'M210135', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'4.9000', N'6.2000', N'-1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'106610', N'2287', N'202110130032', N'JC61-04434A', N'JC61-04434A', N'JOINT-SHAFT -PICKUP', N'JC61-04434A', N'邮件招标', N'M210136', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'14.8000', N'11.3000', N'3.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'106844', N'2288', NULL, N'风扇支撑板', N'H7B02185F', N'风扇支撑板', N'风扇支撑板', NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'107965', N'2289', N'202110200088', N'治具', N'TS  Φ5 SUS SENSOR _ 2 DIES _ 毛细管', N'治具', N'治具', N'邮件招标', N'L210021', N'连续模', N'1', N'2', N'2021/10/26', N'根据客户要求提供', N'客户', N'0.2000', N'0.1400', N'0.0600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'107965', N'2290', N'202110200089', N'治具', N'TS  Φ5  SUS SENSOR _ 2 DIES _ 注入口', N'治具', N'治具', N'邮件招标', N'L210022', N'连续模', N'1', N'2', N'2021/10/26', N'根据客户要求提供', N'客户', N'0.2000', N'0.1400', N'0.0600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'107965', N'2291', N'202110200091', N'治具', N'TS  Φ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'治具', N'治具', N'邮件招标', N'L210023', N'连续模', N'1', N'1', N'2021/10/26', N'根据客户要求提供', N'客户', N'0.1000', N'0.0700', N'0.0300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'107965', N'2292', N'202110200092', N'治具', N'TS  Φ5.8  SUS SENSOR _ 2 DIES _ 注入口', N'治具', N'治具', N'邮件招标', N'L210024', N'连续模', N'1', N'1', N'2021/10/26', N'根据客户要求提供', N'客户', N'0.1000', N'0.0700', N'0.0300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'109051', N'2293', N'202110260017', N'JC61-04436A', N'JC61-04436A', N'FRAME RIGHT', N'JC61-04436A', N'邮件招标', N'M210137', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'23.5000', N'19.4000', N'4.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'109051', N'2294', N'202110260018', N'JC61-04932A', N'JC61-04932A', N'PLATE-GROUND FUSER', N'JC61-04932A', N'邮件招标', N'M210138', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'5.6000', N'3.2000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'109051', N'2295', N'202110260019', N'JC61-04933A', N'JC61-04933A', N'PLATE-GROUND PR', N'JC61-04933A', N'邮件招标', N'M210139', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'5.9000', N'2.2000', N'3.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'109051', N'2296', N'202110260020', N'JC61-05665A', N'JC61-05665A', N'PLATE-GROUND ITB', N'JC61-05665A', N'邮件招标', N'M210140', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'3.1000', N'1.9000', N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'109897', N'2297', N'202110300052', N'65YIU71', N'D07', N'65YIU71  D07', N'模具备件', N'邮件招标', N'L210025', N'连续模', N'1', N'4', N'2021/11/09', N'4', N'客户', N'0.3600', N'0.3200', N'0.0400', NULL, N'材质：SKH-9')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'109897', N'2298', N'202110300053', N'65YIU71', N'D11', N'65YIU71  D11', N'模具备件', N'邮件招标', N'L210026', N'连续模', N'1', N'1', N'2021/11/09', N'1', N'客户', N'0.0900', N'0.0800', N'0.0100', NULL, N'材质：SKH-9')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'110545', N'2299', N'202111030041', N'脱料板', N'脱料板', N'脱料板', N'脱料板', N'邮件招标', N'L210027', N'连续模', N'1', N'1', N'2021/11/13', N'根据客户要求提供', N'客户', N'1.2000', N'1.0416', N'0.1584', NULL, N'软料P20的材质')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112211', N'2300', N'202111120090', N'变频基站空调', N'2160620', N'PC1-2160620-1/4-4/4-A', N'电器盒', N'邮件招标', N'M210141', N'工程模', N'4', N'1', N'2021/12/15', N'40套', N'客户', N'12.6000', N'12.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112211', N'2301', N'202111120091', N'变频基站空调', N'2170619', N'PC1-2170619-1/3-3/3-A', N'电气盒盖', N'邮件招标', N'M210142', N'工程模', N'3', N'1', N'2021/12/15', N'40套', N'客户', N'6.0000', N'6.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112211', N'2302', N'202111120092', N'变频基站空调', N'2170613', N'PC1-2170613-1/4-4/4-A', N'隔板', N'邮件招标', N'M210143', N'工程模', N'4', N'1', N'2021/12/15', N'40套', N'客户', N'9.6000', N'9.7000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112211', N'2303', N'202111120093', N'变频基站空调', N'2170614', N'PC1-2170614-1/3-3/3-A', N'固定板', N'邮件招标', N'M210144', N'工程模', N'3', N'1', N'2021/12/15', N'40套', N'客户', N'4.6000', N'4.7000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112211', N'2304', N'202111120094', N'变频基站空调', N'2170617', N'PC1-2170617-1/3-3/3-A', N'后板', N'邮件招标', N'M210145', N'工程模', N'3', N'1', N'2021/12/15', N'40套', N'客户', N'19.0000', N'19.8000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112211', N'2305', N'202111120095', N'变频基站空调', N'2170612', N'PC1-2170612-1/3-3/3-A', N'后板', N'邮件招标', N'M210146', N'工程模', N'3', N'1', N'2021/12/15', N'40套', N'客户', N'14.2000', N'14.9000', N'-0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2306', N'202111120066', N'H4A 箱体', N'2093844', N'2093844', N'密封板', N'邮件招标', N'M210147', N'工程模', N'3', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'7.5000', N'7.6000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2307', N'202111120067', N'H4A 箱体', N'2093845', N'2093845', N'密封板', N'邮件招标', N'M210148', N'连续模', N'1', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'2.1000', N'2.5000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2308', N'202111120068', N'H4A 箱体', N'2082464.D', N'2082464.D', N'导轨', N'邮件招标', N'M210149', N'工程模', N'3', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'5.0000', N'5.4000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2309', N'202111120069', N'H4A 箱体', N'2107781.A', N'2107781.A', N'导轨', N'邮件招标', N'M210150', N'工程模', N'3', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'5.0000', N'5.1000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2310', N'202111120070', N'H4A 箱体', N'2110800.A', N'2110800.A', N'挡板', N'邮件招标', N'M210151', N'工程模', N'3', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'2.0000', N'2.2000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2311', N'202111120071', N'H4A 箱体', N'2093894.C', N'2093894.C', N'支撑件', N'邮件招标', N'M210152', N'工程模', N'3', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'7.0000', N'7.1000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2312', N'202111120072', N'H4A 箱体', N'2093967.C', N'2093967.C', N'支撑件', N'邮件招标', N'M210153', N'工程模', N'2', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'2.5000', N'2.8000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2313', N'202111120073', N'H4A 箱体', N'2082493.C', N'2082493.C', N'支撑件', N'邮件招标', N'M210154', N'工程模', N'2', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'2.5000', N'2.8000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2314', N'202111120074', N'H4A 箱体', N'2082496.D', N'2082496.D', N'支撑件', N'邮件招标', N'M210155', N'工程模', N'2', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'2.5000', N'2.8000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2315', N'202111120075', N'H4A 箱体', N'2082519.E', N'2082519.E', N'支撑件', N'邮件招标', N'M210156', N'工程模', N'2', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'5.0000', N'5.1000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2316', N'202111120076', N'H4A 箱体', N'2082520.E', N'2082520.E', N'风机板', N'邮件招标', N'M210157', N'工程模', N'4', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'7.0000', N'7.3000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2317', N'202111120077', N'H4A 箱体', N'2082521.E', N'2082521.E', N'风机板', N'邮件招标', N'M210158', N'工程模', N'4', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'2.0000', N'2.2000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2318', N'202111120078', N'H4A 箱体', N'2082522.C', N'2082522.C', N'安装板', N'邮件招标', N'M210159', N'连续模', N'1', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'2.5000', N'2.8000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2319', N'202111120079', N'H4A 箱体', N'2082634.C', N'2082634.C', N'固定板', N'邮件招标', N'M210160', N'连续模', N'1', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'1.2000', N'1.3000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112275', N'2320', N'202111120080', N'H4A 箱体', N'2093962.B', N'2093962.B', N'固定板', N'邮件招标', N'M210161', N'连续模', N'1', N'1', N'2021/12/10', N'根据客户要求提供', N'客户', N'1.2000', N'1.4000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112407', N'2323', N'202111130085', N'   防护罩', N'1922043', N' 防护罩', N'防护罩', N'邮件招标', N'M210162', N'连续模', N'1', N'1', N'2021/12/3', N'根据客户要求提供', N'瑞利杰', N'10.0000', N'10.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'112407', N'2328', N'202111170009', N'   法兰', N'1576853', N'法兰', N'前板', N'邮件招标', N'M210163', N'工程模', N'4', N'1', N'2021/12/8', N'根据客户要求提供', N'瑞利杰', N'10.0000', N'10.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'113399', N'2329', N'202111190019', N' BCD-275W', N'2239319', N'B01081786', N'左中铰链', N'邮件招标', N'M210164', N'工程模', N'4', N'1', N'2021/12/19', N'根据客户要求提供', N'客户', N'7.0000', N'4.8000', N'2.2000', NULL, N'P1P2与厂内模号M210095
公用
P3 P4 P5 P6 新制')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114723', N'2330', N'202111260040', N'SC-680WL/AHP可口可乐项目招标7组', N'2244231', N'L01080322', N'上铰链部件', N'邮件招标', N'M210165', N'工程模', N'3', N'1', N'21/12/31', N'根据客户要求提供', N'客户', N'3.2000', N'2.9000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114723', N'2331', N'202111260041', N'SC-680WL/AHP可口可乐项目招标7组', N'2244232', N'L01080323', N'铰链部件', N'邮件招标', N'M210166', N'工程模', N'4', N'1', N'21/12/31', N'根据客户要求提供', N'客户', N'4.4000', N'4.4000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114723', N'2332', N'202111260042', N'SC-680WL/AHP可口可乐项目招标7组', N'2244250', N'L04051699', N'底部加强铁右', N'邮件招标', N'M210167', N'工程模', N'4', N'1', N'21/12/31', N'根据客户要求提供', N'客户', N'11.0000', N'10.7000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114723', N'2333', N'202111260043', N'SC-680WL/AHP可口可乐项目招标7组', N'2244251', N'L04051700', N'底部加强铁左', N'邮件招标', N'M210168', N'工程模', N'4', N'1', N'21/12/31', N'根据客户要求提供', N'客户', N'2.8000', N'3.4000', N'-0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114770', N'2334', N'202111260065', N'302Z205030', N'302Z205030', N'302Z205030', N'302Z205030', N'邮件招标', N'M210174', N'工程模', N'2', N'1', N'2021/12/25', N'1', N'客户', N'0.0000', N'3.1800', N'-3.1800', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114775', N'2335', N'202111260029', N'SC-680WL_AHP可口可乐项目5组', N'2244254', N'L04060218', N'上前梁', N'邮件招标', N'M210169', N'工程模', N'6', N'1', N'2021/12/31', N'根据客户要求提供', N'客户', N'13.0000', N'10.9000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114775', N'2336', N'202111260030', N'SC-680WL_AHP可口可乐项目5组', N'2244245', N'L04051697', N'上前梁加强铁', N'邮件招标', N'M210170', N'工程模', N'5', N'1', N'2021/12/31', N'根据客户要求提供', N'客户', N'11.0000', N'7.5000', N'3.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114775', N'2337', N'202111260031', N'SC-680WL_AHP可口可乐项目5组', N'2244253', N'L04060217', N'上前梁加强铁', N'邮件招标', N'M210171', N'工程模', N'7', N'1', N'2021/12/31', N'根据客户要求提供', N'客户', N'16.5000', N'13.7000', N'2.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114775', N'2338', N'202111260032', N'SC-680WL_AHP可口可乐项目5组', N'2244255', N'L04051701', N'下前梁加强铁', N'邮件招标', N'M210172', N'工程模', N'5', N'1', N'2021/12/31', N'根据客户要求提供', N'客户', N'12.0000', N'11.9000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'114775', N'2339', N'202111260033', N'SC-680WL_AHP可口可乐项目5组', N'2244256', N'L04051702', N'下前梁加强铁', N'邮件招标', N'M210173', N'工程模', N'3', N'1', N'2021/12/31', N'根据客户要求提供', N'客户', N'3.0000', N'2.7000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115388', N'2340', N'202111300027', N'86WR32A ', N'1274170', N'金属支架\RSAG8.038.8918\中性\ROH', N'金属支架', N'BID20211124007', N'M210175', N'连续模', N'1', N'221000', N'2021/12/25', N'根据客户要求提供', N'瑞利杰', N'4.0000', N'2.7000', N'1.3000', N'1.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115388', N'2341', N'202111300028', N'86WR81A ', N'1274321', N'金属支架\RSAG8.038.8945\中性\ROH
', N'金属支架', N'BID20211124006', N'M210176', N'连续模', N'1', N'15000', N'2021/12/25', N'根据客户要求提供', N'瑞利杰', N'1.5000', N'1.8000', N'-0.3000', N'0.4000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2342', N'202112020051', N'JC63-04204A', N'JC63-04204A', N'PLATE-ELECTRODE_DR', N'JC63-04204A', N'邮件招标', N'M210177', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'4.9000', N'2.5000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2343', N'202112020052', N'JC63-04205A', N'JC63-04205A

', N'PLATE-ELECTRODE SR', N'JC63-04205A', N'邮件招标', N'M210178', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'4.9000', N'2.3000', N'2.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2344', N'202112020053', N'JC61-06032A', N'JC61-06032A', N'PLATE-SPRING_P MOTOR', N'JC61-06032A', N'邮件招标', N'M210179', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'2.5000', N'2.4000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2345', N'202112020054', N'JC61-04612A', N'JC61-04612A', N'PLATE-GROUND GUIDE B ITB', N'JC61-04612A', N'邮件招标', N'M210180', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'5.5000', N'2.0000', N'3.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2346', N'202112020055', N'JC61-04616A', N'JC61-04616A', N'PLATE-GROUND CLEAN ITB', N'JC61-04616A', N'邮件招标', N'M210181', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'9.0000', N'2.5000', N'6.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2347', N'202112020056', N'JC61-04608A', N'JC61-04608A', N'PLATE-GROUND CONNECT TENSION', N'JC61-04608A', N'邮件招标', N'M210182', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'5.5000', N'2.3000', N'3.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2348', N'202112020057', N'JC61-04502A', N'JC61-04502A', N'BRACKET-DRIVE PICKUP F', N'JC61-04502A', N'邮件招标', N'M210183', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'4.8000', N'2.2000', N'2.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2349', N'202112020058', N'JC61-04115A', N'JC61-04115A', N'BRACKET-DEVE GEAR', N'JC61-04115A', N'邮件招标', N'M210184', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'4.3000', N'2.1000', N'2.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2350', N'202112020059', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEET', N'JC61-08567A', N'邮件招标', N'M210185', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'起和', N'15.0000', N'14.0000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115845', N'2351', N'202112020060', N'JC61-08563A', N'JC61-08563A', N'
BRACKET DRIVE-MAIN', N'JC61-08563A', N'邮件招标', N'M210186', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'8.8000', N'9.3000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115848', N'2352', N'202112020068', N'G1S/G1Z/G1X/G1W/G1R', N'1465762', N'电器盒盖', N'电器盒盖', N'邮件招标', N'M210187', N'连续模', N'1', N'1', N'2021/12/28', N'根据客户要求提供', N'客户', N'9.5000', N'9.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115848', N'2353', N'202112020069', N'W3D/W5F', N'1928291/1928292
1928324/1928325', N'面板冲孔模', N'面板冲孔模', N'邮件招标', N'M210188', N'连续模', N'1', N'1', N'2021/12/28', N'根据客户要求提供', N'客户', N'4.2000', N'4.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'115848', N'2354', N'202112020070', N'W5D/W6B', N'1928322/1928293
1928329/1928327', N'面板冲孔模', N'面板冲孔模', N'邮件招标', N'M210189', N'连续模', N'1', N'1', N'2021/12/28', N'根据客户要求提供', N'客户', N'4.6000', N'4.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'116353', N'2355', N'202112040061', N'海尔75寸壁挂', N'海尔75寸壁挂', N'壁挂支架', N'壁挂支架', N'邮件招标', N'M210209', N'连续模', N'1', N'1', N'2021/12/25', N'根据客户要求提供', N'瑞利杰', N'8.0000', N'6.8000', N'1.2000', N'0.6610', N'产品单价未税
模具费分摊
分摊数量1万件，产品分摊单价1.369元（未税）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117078', N'2356', N'202112080054', N'86WR32A ', N'1274177', N'RSAG8.038.8923\中性\ROH
', N'金属支架', N'BID20211202004', N'M210190', N'连续模', N'1', N'50000', N'21/12/28', N'根据客户要求提供', N'瑞利杰', N'4.6000', N'4.5000', N'0.1000', N'1.4000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117078', N'2357', N'202112080055', N'86WR32A ', N'1274178', N'RSAG8.038.8924\中性\ROH
', N'金属支架', N'BID20211202004', N'M210191', N'连续模', N'1', N'50000', N'21/12/28', N'根据客户要求提供', N'瑞利杰', N'4.6000', N'4.5000', N'0.1000', N'1.4000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117366', N'2358', N'202112100008', N'ARACCD20517AB_01', N'ARACCD20517AB_01', N'ARACCD20517AB_01', N'ARACCD20517AB_01', N'邮件招标', N'M210206', N'工程模', N'5', N'1', N'2022/01/04', N'根据客户要求提供', N'客户', N'2.5000', N'1.2500', N'1.2500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117379', N'2359', N'202112100011', N'48寸背板', N'pg_48_chassis_1206', N'pg_48_chassis_1206', N'pg_48_chassis_1206', N'邮件招标', N'M210192', N'工程模', N'8', N'1', N'D+30', N'根据客户要求提供', N'客户', N'69.0000', N'62.7000', N'6.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117379', N'2360', N'202112100012', N'端子板', N'pg48_side_io_bkt_1206', N'pg48_side_io_bkt_1206', N'pg48_side_io_bkt_1206', N'邮件招标', N'M210193', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.8000', N'4.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117379', N'2361', N'202112100013', N'端子板', N'pg48_bottom_io_bkt_1206_stp', N'pg48_bottom_io_bkt_1206_stp', N'pg48_bottom_io_bkt_1206_stp', N'邮件招标', N'M210194', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.2000', N'4.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117380', N'2362', N'202112100011', N'48寸背板', N'pg_48_chassis_1206', N'pg_48_chassis_1206', N'pg_48_chassis_1206', N'邮件招标', N'系统生成', N'工程模', N'8', N'1', N'D+30', N'根据客户要求提供', N'客户', N'69.0000', N'69.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117380', N'2363', N'202112100012', N'端子板', N'pg48_side_io_bkt_1206', N'pg48_side_io_bkt_1206', N'pg48_side_io_bkt_1206', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.5000', N'4.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'117380', N'2364', N'202112100013', N'端子板', N'pg48_bottom_io_bkt_1206_stp', N'pg48_bottom_io_bkt_1206_stp', N'pg48_bottom_io_bkt_1206_stp', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.5000', N'4.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2365', N'202112140038', N' BRT35273_001', N'BRT35273_001', N'BRT35273_001', N'BRT35273_001', N'邮件招标', N'M210195', N'工程模', N'5', N'1', N'2022/1/15 ', N'根据客户要求提供', N'客户', N'10.0000', N'10.0000', N'0.0000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2366', N'202112140039', N'BRT28975_001', N'BRT28975_001', N'BRT28975_001', N'BRT28975_001', N'邮件招标', N'M210196', N'工程模', N'5', N'1', N'2022/1/15 ', N'根据客户要求提供', N'客户', N'10.2000', N'10.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2367', N'202112140040', N'BDT70146_001', N'BDT70146_001', N'BDT70146_001', N'BDT70146_001', N'邮件招标', N'M210197', N'连续模', N'1', N'1', N'2022/1/15 ', N'根据客户要求提供', N'客户', N'18.0000', N'18.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2368', N'202112140042', N'BRA67349_002.0001BRA67437', N'BRA67349_002.0001
BRA67437', N'BRA67349_002.0001
BRA67437', N'BRA67349_002.0001BRA67437', N'邮件招标', N'M210198', N'连续模', N'1', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'11.3000', N'11.3000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2369', N'202112140043', N'BRA66922_001', N'BRA66922_001', N'BRA66922_001', N'BRA66922_001', N'邮件招标', N'M210199', N'连续模', N'1', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'8.0000', N'8.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2370', N'202112140044', N'BRT28977_001', N'BRT28977_001', N'BRT28977_001', N'BRT28977_001', N'邮件招标', N'M210200', N'连续模', N'1', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'4.5000', N'4.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2371', N'202112140045', N'BRT10603_001', N'BRT10603_001', N'BRT10603_001', N'BRT10603_001', N'邮件招标', N'M210201', N'连续模', N'1', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'11.0000', N'11.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2372', N'202112140046', N'BOB43967_001', N'BOB43967_001', N'BOB43967_001', N'BOB43967_001', N'邮件招标', N'M210202', N'工程模', N'4', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'8.0000', N'8.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2373', N'202112140047', N'BRA67478_002.0001', N'BRA67478_002.0001', N'BRA67478_002.0001', N'BRA67478_002.0001', N'邮件招标', N'M210203', N'工程模', N'3', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'4.5000', N'4.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2374', N'202112140048', N'BRA67453_002.0001', N'BRA67453_002.0001', N'BRA67453_002.0001', N'BRA67453_002.0001', N'邮件招标', N'M210204', N'工程模', N'5', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'8.0000', N'8.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118228', N'2375', N'202112140049', N'BRT28979_002.0001', N'BRT28979_002.0001', N'BRT28979_002.0001', N'BRT28979_002.0001', N'邮件招标', N'M210205', N'工程模', N'5', N'1', N'2022/1/15', N'根据客户要求提供', N'客户', N'9.5000', N'9.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118393', N'2376', NULL, N'M210055', N'RDN22101', NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118831', N'2377', N'202112180014', N'出口日本135W 160W钢板门', N'2243228', N'B09081311
LX-00036663-001', N'箱底板', N'邮件招标', N'M210207', N'工程模', N'3', N'1', N'2021/01/20', N'根据客户要求提供', N'客户', N'16.3000', N'11.4000', N'4.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'118878', N'2378', N'202112180031', N'JC61-06960A', N'JC61-06960A', N'JC61-06960A', N'JC61-06960A', N'邮件招标', N'M210208', N'连续模', N'1', N'1', N'D+20', N'根据客户要求提供', N'起和', N'0.0000', N'0.0000', N'0.0000', NULL, N'“0”代表价格待定

P2B 新制')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119385', N'2379', N'202112230026', N'86WZ81A', N'1275313', N'金属支架\RSAG8.038.8995\中性\ROH
', N'金属支架', N'金属支架\RSAG8.038.8995\中性\ROH已', N'M210210', N'连续模', N'1', N'1', N'2022/01/11', N'根据客户要求提供', N'瑞利杰', N'6.5000', N'5.4000', N'1.1000', N'4.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119692', N'2380', N'202112230035', N'75E80GAVS ', N'1274742', N' 底座连接支架\RSAG8.038.8962\ROH', N' 底座连接支架', N'BID20211217005', N'M210211', N'工程模', N'2', N'15000', N'2022/01/13', N'根据客户要求提供', N'瑞利杰', N'11.0000', N'13.1000', N'-2.1000', N'16.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2381', N'202112240048', N'JC61-03779A', N'JC61-03779A', N'FRAME FUSER', N'JC61-03779A', N'邮件招标', N'M210212', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'8.2000', N'5.7000', N'2.5000', NULL, N'业务费“0”代表业务费待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2382', N'202112240049', N'JC61-03783AJC61-03784A', N'JC61-03783A
JC61-03784A', N'BRACKET PR L/BRACKET-PR_R', N'JC61-03783AJC61-03784A', N'邮件招标', N'M210213', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'10.9000', N'3.4000', N'7.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2383', N'202112240050', N'JC61-04438A', N'JC61-04438A', N'PLATE-IDLE-HOLDER', N'JC61-04438A', N'邮件招标', N'M210214', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'6.2000', N'7.1000', N'-0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2384', N'202112240051', N'JC61-04438A', N'JC61-04438A', N'PLATE-IDLE-HOLDER', N'JC61-04438A', N'邮件招标', N'M210215', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'6.2000', N'7.1000', N'-0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2385', N'202112240052', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEFT', N'JC61-08567A', N'邮件招标', N'M210216', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'起和', N'24.5000', N'14.7000', N'9.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2386', N'202112240053', N'JC61-08563A', N'JC61-08563A', N'BRACKET DRIVE-MAIN', N'JC61-08563A', N'邮件招标', N'M210217', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'12.7000', N'9.8000', N'2.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2387', N'202112240054', N'JC61-04434A', N'JC61-04434A', N'BRACKET-LSU', N'JC61-04434A', N'邮件招标', N'M210218', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'21.5000', N'11.9000', N'9.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2388', N'202112240055', N'JC61-04436A', N'JC61-04436A', N'FRAME-RIGHT', N'JC61-04436A', N'邮件招标', N'M210219', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'36.0000', N'19.8000', N'16.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2389', N'202112240056', N'JC63-05302A', N'JC63-05302A', N' SHIELD-CONTROLLER', N'JC63-05302A', N'邮件招标', N'M210220', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'21.0000', N'10.8000', N'10.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2390', N'202112240057', N'JC61-05709A', N'JC61-05709A', N'FRAME-BASE RIGHT', N'JC61-05709A', N'邮件招标', N'M210221', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'起和', N'64.5000', N'28.3000', N'36.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119963', N'2391', N'202112240058', N'JC61-05695A', N'JC61-05695A', N'BRACKET-DRIVE MAIN', N'JC61-05695A', N'邮件招标', N'M210222', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'32.5000', N'10.2000', N'22.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119971', N'2392', N'202112230119', N'E2UB MCM ', N'26379358', N'26379358', N'26379358', N'邮件招标', N'M210223', N'连续模', N'1', N'1', N'2022/01/20', N'根据客户要求提供', N'客户', N'8.0000', N'6.0000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'119971', N'2393', N'202112230120', N'E2UB MCM ', N'26379359', N'26379359', N'26379359', N'邮件招标', N'M210224', N'连续模', N'1', N'1', N'2022/01/20', N'根据客户要求提供', N'客户', N'9.0000', N'7.5000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'121142', N'2394', N'202112310033', N'前板', N'2021703', N'前板\北斗\X04020218\PCM
', N'X04020218', N'BID20211206001', N'M220001', N'工程模', N'6', N'1', N'D+45', N'根据客户要求提供', N'瑞利杰', N'100.0000', N'108.2000', N'-8.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'121193', N'2395', N'202112310050', N'75L9H', N'1275620', N'金属支架
RSAG8.038.9001', N'金属支架', N'BID20211228004', N'M220002', N'工程模', N'2', N'80000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'5.7000', N'4.6000', N'1.1000', N'3.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'121193', N'2396', N'202112310051', N'75L9H', N'1275631', N'金属支架\RSAG8.038.9001\中性\ROH
', N'金属支架', N'BID20211228004', N'M220003', N'连续模', N'1', N'80000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.0000', N'2.8000', N'1.2000', N'0.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'122448', N'2397', N'202201060025', N'D10334_REV01_TS BRACKET', N'D10334_REV01_TS BRACKET', N'TS  BRACKET
TSR BRACKET', N'TS  BRACKETTSR BRACKET', N'邮件招标', N'M220004', N'连续模', N'1', N'1', N'2022/01/20', N'根据客户要求提供', N'瑞利杰', N'5.3000', N'3.1000', N'2.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'123047', N'2398', N'202201110016', N'日本机内桶法兰', N'2015938', N'X04030363_A', N'内桶法兰', N'邮件招标', N'M220005', N'工程模', N'4', N'1', N'22/02/26', N'根据客户要求提供', N'瑞利杰', N'13.0000', N'13.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'123123', N'2399', N'202201110062', N'JC61-06807A_006', N'JC61-06807A_006', N'JC61-06807A_006', N'JC61-06807A', N'邮件招标', N'M220006', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'13.2000', N'8.3000', N'4.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'123123', N'2400', N'202201110063', N'JC61-06813A_006.prt', N'JC61-06813A_006.prt', N'JC61-06813A_006.prt', N'JC61-06813A', N'邮件招标', N'M220007', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'8.0000', N'4.9000', N'3.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'123123', N'2401', N'202201110064', N'JC61-06184A', N'JC61-06184A', N'JC61-06184A', N'JC61-06184A', N'邮件招标', N'M220008', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'23.0000', N'9.4000', N'13.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'129747', N'2402', N'202202210051', N'85U7H ', N'1280477', N'金属支架\RSAG8.038.9066\中性\ROH', N'1280477', N'BID20220217002', N'M220009', N'连续模', N'1', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.5000', N'2.4000', N'1.1000', N'0.7500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'130487', N'2403', N'202202250035', N'48A82FEVS  ', N'1280557', N'底座连接支架\RSAG8.038.9072\ROH
', N'底座连接支架', N'BID20220221006', N'M220010', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'10.0000', N'8.7000', N'1.3000', N'9.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131637', N'2404', N'202203020037', N'63C82-20002', N'63C82-20002', N'63C82-20002', N'_BRACKET KB BASE C ', N'邮件招标', N'M220011', N'连续模', N'1', N'1', N'21/03/30', N'根据客户要求提供', N'瑞利杰', N'3.0500', N'1.5364', N'1.5136', NULL, N'业务提成计算=签订合同价格减去接单价格=客户提成')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131637', N'2405', N'202203010125', N'63C82-20004', N'63C82-20004', N'63C82-20004', N'BRACKET SUPPORT CP', N'邮件招标', N'M220012', N'连续模', N'1', N'1', N'21/03/30', N'根据客户要求提供', N'瑞利杰', N'4.4500', N'2.2334', N'2.2166', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2406', N'202203020073', N'治具', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'L220001', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2407', N'202203020072', N'治具', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'L220002', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2408', N'202203020071', N'治具', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'L220003', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2409', N'202203020070', N'治具', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'L220004', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2410', N'202203020069', N'治具', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'L220005', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2411', N'202203020068', N'治具', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'L220006', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2412', N'202203020067', N'治具', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'L220007', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131714', N'2413', N'202203020066', N'治具', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'L220008', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2414', N'202203020073', N'治具', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2415', N'202203020072', N'治具', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2416', N'202203020071', N'治具', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2417', N'202203020070', N'治具', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'TS  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2418', N'202203020069', N'治具', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2419', N'202203020068', N'治具', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'RNTS  Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2420', N'202203020067', N'治具', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'131715', N'2421', N'202203020066', N'治具', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'RNTS  Φ6.8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136244', N'3404', N'202203230037', N'背板', N'上背板托板夹板', N'C20015201~05', N'备件', N'邮件', N'L220009', N'连续模', N'1', N'13', N'D+7', N'13', N'客户', N'0.1695', N'0.1695', N'0.0000', NULL, N'无需开发票，支付现金')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136346', N'3405', N'202203240018', N'550', N'2265285', N'LX-00038467-014 
X04020333', N'后盖板', N'邮件招标', N'M220013', N'工程模', N'4', N'1', N'2022/04/30', N'根据客户要求提供', N'客户', N'14.0000', N'13.3000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136346', N'3406', N'202203240019', N'550', N'2265297', N'LX-00038467-016
X04030555', N'防火罩上 ', N'邮件招标', N'M220014', N'工程模', N'6', N'1', N'2022/04/30', N'根据客户要求提供', N'客户', N'5.6000', N'6.0000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3407', N'202203260029', N'JC66-03318A', N'JC66-03318A', N'JC66-03318A', N'JC66-03318A', N'邮件招标', N'M220015', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'4.4000', N'6.7000', N'-2.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3408', N'202203260030', N'JC63-04198A', N'JC63-04198A', N'JC63-04198A', N'JC63-04198A', N'邮件招标', N'M220016', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'5.7000', N'3.5000', N'2.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3409', N'202203260031', N'JC63-04197A', N'JC63-04197A', N'JC63-04197A', N'JC63-04197A', N'邮件招标', N'M220017', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'5.7000', N'3.2000', N'2.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3410', N'202203260032', N'JC63-03482A', N'JC63-03482A', N'JC63-03482A', N'JC63-03482A', N'邮件招标', N'M220018', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'新兴', N'5.9000', N'3.4000', N'2.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3411', N'202203260033', N'JC61-04506A', N'JC61-04506A', N'JC61-04506A', N'JC61-04506A', N'邮件招标', N'M220019', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'8.5000', N'7.2000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3412', N'202203260034', N'JC61-04501A', N'JC61-04501A', N'JC61-04501A', N'JC61-04501A', N'邮件招标', N'M220020', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'起和', N'19.0000', N'9.8000', N'9.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3413', N'202203260035', N'JC61-05673A', N'JC61-05673A', N'JC61-05673A', N'JC61-05673A', N'邮件招标', N'M220021', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'起和', N'36.0000', N'25.6000', N'10.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3414', N'202203260036', N'JC61-07060A', N'JC61-07060A', N'JC61-07060A', N'JC61-07060A', N'邮件招标', N'M220022', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'11.0000', N'8.3000', N'2.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'136888', N'3415', N'202203260037', N'JC61-04003A', N'JC61-04003A', N'JC61-04003A', N'JC61-04003A', N'邮件招标', N'M220023', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'起和', N'4.3000', N'2.7000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'143620', N'3416', N'202204280005', N'2T1M3-00001', N'2T1M3-00001', N'Pillar-Left PAR 92', N'2T1M3-00001', N'邮件招标', N'M220024', N'工程模', N'7', N'1', N'D+30', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.5400', N'-1.5400', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'143620', N'3417', N'202204280006', N'2T1M3-00002', N'2T1M3-00002', N'Pillar-Right PAR 92', N'2T1M3-00002', N'邮件招标', N'M220025', N'工程模', N'7', N'1', N'D+30', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.4300', N'-1.4300', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'143620', N'3418', N'202204280007', N'2T1M7-00002', N'2T1M7-00002', N'Pillar-Left PAR 108', N'2T1M7-00002', N'邮件招标', N'M220026', N'工程模', N'9', N'1', N'D+30', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'2.5600', N'-2.5600', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'143620', N'3419', N'202204280008', N'2T1M7-00003', N'2T1M7-00003', N'Pillar-Right PAR 108', N'2T1M7-00003', N'邮件招标', N'M220027', N'工程模', N'7', N'1', N'D+30', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.6000', N'-1.6000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'144765', N'3420', N'202205070039', N'前板支撑片', N'0180100342', N'M31117C2781', N'前板支撑片', N'邮件招标', N'M220028', N'连续模', N'1', N'1', N'2022/06/01', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'1.9000', N'-1.9000', N'1.1900', N'“0”代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3421', N'202205120047', N'65A55FXAT', N'1282634', N'RSAG8.038.9201 ', N'壁挂支架', N'BID20220506001', N'M220029', N'连续模', N'1', N'42000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'2.6000', N'2.9000', N'-0.3000', N'2.5300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3422', N'202205120052', N'PT1-2 ', N'1284021', N'RSAG8.038.9227', N'上壳', N'BID20220507010', N'M220030', N'工程模', N'3', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'8.0000', N'8.0000', N'0.0000', N'30.0100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3423', N'202205120053', N'PT1-2 ', N'1284029', N'RSAG8.038.9228', N'下壳', N'BID20220507010', N'M220031', N'工程模', N'4', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'10.3000', N'10.3000', N'0.0000', N'25.0800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3424', N'202205120054', N'PT1-2 ', N'1284032
', N'
RSAG8.038.9229', N'盖板', N'BID20220507010', N'M220032', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.2000', N'3.2000', N'0.0000', N'6.8400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3425', N'202205120055', N'PT1-2 ', N'1284033
', N'RSAG8.038.9230', N'电机固定-1', N'BID20220507009', N'M220033', N'工程模', N'3', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'2.0000', N'2.0000', N'0.0000', N'1.0700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3426', N'202205120056', N'PT1-2 ', N'1284034
', N'RSAG8.038.9231', N'电机固定-2', N'BID20220507009', N'M220034', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.2000', N'1.2000', N'0.0000', N'0.6300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3427', N'202205120057', N'PT1-2 ', N'1284035
', N'RSAG8.038.9232', N'电机固定-3', N'BID20220507009', N'M220035', N'工程模', N'4', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.1000', N'3.1000', N'0.0000', N'2.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3428', N'202205120058', N'PT1-2 ', N'1284037
', N'RSAG8.038.9233', N'电机固定-4', N'BID20220507009', N'M220036', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.1000', N'1.1000', N'0.0000', N'0.6600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3429', N'202205120059', N'PT1-2 ', N'1284038
', N'RSAG8.038.9234', N'电机固定-5', N'BID20220507009', N'M220037', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.0000', N'1.0000', N'0.0000', N'0.5200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3430', N'202205120060', N'PT1-2 ', N'1284039
', N'RSAG8.038.9235', N'电机固定垫片', N'BID20220507009', N'M220038', N'连续模', N'1', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'0.7000', N'0.7000', N'0.0000', N'0.3200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3431', N'202205120061', N'PT1-2 ', N'1284041
', N'RSAG8.038.9236', N'支撑-2', N'BID20220424001', N'M220039', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.3000', N'1.3000', N'0.0000', N'1.6900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3432', N'202205120064', N'PT1-2 ', N'1284042
', N'RSAG8.038.9237', N'支撑-3', N'BID20220424001', N'M220040', N'工程模', N'3', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.1000', N'3.1000', N'0.0000', N'5.2400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3433', N'202205120062', N'PT1-2 ', N'1284043
', N'RSAG8.038.9238', N'支撑-3-2', N'BID20220424001', N'M220041', N'工程模', N'3', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.1000', N'3.1000', N'0.0000', N'5.2300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3434', N'202205120063', N'PT1-2 ', N'1284044
', N'RSAG8.038.9239', N'支撑板', N'BID20220424001', N'M220042', N'工程模', N'1', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.5000', N'3.5000', N'0.0000', N'36.0300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3435', N'202205120065', N'PT1-2 ', N'1284045
', N'RSAG8.038.9240', N'大支撑-焊接-112438', N'BID20220424001', N'M220043', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.6000', N'4.6000', N'0.0000', N'54.2800', N'组合件与大支撑-焊接-2组合')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'145771', N'3436', N'202205120066', N'PT1-2 ', N'1284045
', N'RSAG8.038.9240', N'大支撑-焊接-222439', N'BID20220424001', N'M220044', N'工程模', N'1', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.7000', N'1.7000', N'0.0000', N'4.5500', N'组合件与大支撑-焊接-1组合')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'146098', N'3437', N'202205160019', N'支撑板', N' H7D08819', N'支撑板', N'支撑板', N'未招标内部新开', N'M220045', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'6.9000', N'-6.9000', NULL, N'“0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'146367', N'3438', N'202205170027', N' BCD-275W', N'2239319 ', N'B01081786', N'左中铰链', N'邮件招标', N'系统生成', N'工程模', N'6', N'1', N'D+20', N'根据客户要求提供', N'客户', N'7.0000', N'4.8000', N'2.2000', NULL, N'P1 P2 共用M210095模具
只新开P3~P6工程')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'147393', N'3439', N'202205230106', N'门模块', N'2202756', N'X04010468', N'铰链加强板', N'邮件招标', N'M220050', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.8000', N'6.7000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'147728', N'3440', N'202205250040', N'100L5HE', N'1284837', N'金属支架\RSAG8.038.9262\中性\ROH
', N'金属支架', N'BID20220512004', N'M220046', N'工程模', N'3', N'30000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'9.0000', N'8.8000', N'0.2000', N'4.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'147728', N'3441', N'202205250041', N'100L5HE', N'1284838', N'金属支架\RSAG8.038.9263\中性\ROH
', N'金属支架', N'BID20220512004', N'M220047', N'工程模', N'3', N'30000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'12.0000', N'10.9000', N'1.1000', N'6.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'147728', N'3442', N'202205250042', N'100L5HE', N'1284908', N'金属支架\RSAG8.038.9268\中性\ROH
', N'金属支架', N'BID20220512004', N'M220048', N'连续模', N'1', N'30000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.0000', N'3.6000', N'0.4000', N'1.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'147728', N'3443', N'202205250043', N'100L5HE', N'1284911', N'金属支架\RSAG8.038.9269\中性\ROH
', N'金属支架', N'BID20220512004', N'M220049', N'工程模', N'2', N'30000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.0000', N'1.6000', N'1.4000', N'1.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'148640', N'3444', N'202205310008', N'电器盒', N'H7D06630C', N'H7D06630C', N'电器盒', N'内部制造新增一工程铆合模具', N'M220051', N'工程模', N'1', N'1', N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.5000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'150529', N'4444', N'202206060041', N'100L5HE ', N'1284839', N'RSAG8.038.9264\中性\ROH 
', N'金属支架', N'BID20220526007', N'M220052', N'工程模', N'2', N'30000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'5.0000', N'4.6000', N'0.4000', N'3.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'151223', N'4445', N'202206100001', N'65MZ9B', N'1285781', N'
RSAG8.038.9312', N'连屏支架', N'BID20220605001', N'M220053', N'连续模', N'1', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.8000', N'3.0000', N'0.8000', N'0.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'151223', N'4446', N'202206100002', N'65MZ9B', N'1285782', N'
RSAG8.038.9313', N'wifi连屏支架', N'BID20220605001', N'M220054', N'工程模', N'2', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.0000', N'2.9000', N'0.1000', N'1.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'151223', N'4447', N'202206100003', N'65MZ9B', N'1285783', N'
RSAG8.038.9314', N'扬声器支架', N'BID20220605001', N'M220055', N'工程模', N'2', N'20000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'2.5000', N'2.5000', N'0.0000', N'1.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'151223', N'4448', N'202206100004', N'65MZ9B', N'1285784', N'RSAG8.038.9315', N'下挡板', N'BID20220605001', N'M220056', N'工程模', N'4', N'5000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.8000', N'3.4000', N'0.4000', N'2.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'151223', N'4449', N'202206100005', N'65MZ9B', N'1285785', N'电源板接口支架', N'电源板接口支架', N'BID20220605001', N'M220057', N'连续模', N'1', N'5000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.8000', N'1.9000', N'-0.1000', N'1.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'151621', N'4450', N'202206130026', N'32H1背板', N'JHD315H1H91-TXL1B1', N'JHD315H1H91-TXL1B1', N'背板', N'邮件招标', N'M220058', N'工程模', N'7', N'1', N'D+25', N'根据客户要求提供', N'客户', N'62.0000', N'55.8000', N'6.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'151621', N'4451', N'202206130027', N'40H1背板', N'JHD400H1F01-TXL1', N'JHD400H1F01-TXL1', N'背板', N'邮件招标', N'M220059', N'工程模', N'7', N'1', N'D+25', N'根据客户要求提供', N'客户', N'78.0000', N'71.6000', N'6.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'152043', N'4452', N'202206150052', N'65MZ9B', N'1286108 主件', N'RSAG8.038.8944-01黑 ', N'金属支架', N'BID20220609008', N'M220060', N'工程模', N'4', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'6.2000', N'6.0000', N'0.2000', N'4.6000', N'组合件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'152043', N'4453', N'202206150053', N'65MZ9B', N'1286108 附件', N'RSAG8.038.8944-01黑 --附件', N'金属支架', N'BID20220609008', N'M220061', N'连续模', N'1', N'10000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.5000', N'1.3000', N'0.2000', N'1.6000', N'组合件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'155249', N'4454', N'202206300027', N'65MZ9B', N'1285496', N'RSAG8.038.9292  ', N'摄像头固定支架', N'BID20220627002', N'M220062', N'工程模', N'4', N'3000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.0000', N'3.0000', N'0.0000', N'1.0500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'155249', N'4455', N'202206300028', N'65MZ9B', N'1300951', N'RSAG8.038.9349', N'拼接支架', N'BID20220627002', N'M220063', N'工程模', N'3', N'5000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.7000', N'2.2000', N'-0.5000', N'1.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'155249', N'4456', N'202206300029', N'65MZ9B', N'1300975', N'RSAG8.038.9350', N'磁吸支架', N'BID20220627002', N'M220064', N'连续模', N'1', N'5000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'1.4000', N'1.8000', N'-0.4000', N'0.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'155576', N'4457', N'202207010028', N'BL7M', N'7610963', N'折弯模具', N'Guide Rail', N'邮件招标', N'M220065', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'5.0000', N'2.4000', N'2.6000', NULL, N' 下模7610963与7610964共用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'155576', N'4458', N'202207010029', N'BL7M', N'7610964', N'折弯模具', N'Guide Rail', N'邮件招标', N'M220066', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'3.0000', N'2.4000', N'0.6000', NULL, N' 下模7610963与7610964共用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'156603', N'4459', N'202207060047', N'KWSG40+111', N'KWSG40+111', N'KWSG40+111', N'KWSG40+111', N'无招标自制', N'M220067', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'17.4000', N'-17.4000', NULL, N'内部新开模具 客户无支付费用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'158362', N'4460', N'202207170005', N'H75E(2000)', N'1302043', N'RSAG8.038.9372
', N'角铁', N'BID20220711005-10', N'M220085', N'工程模', N'2', N'20000', N'20220815', N'6', N'瑞利杰', N'1.5500', N'0.9800', N'0.5700', N'1.5600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'160133', N'4461', N'202207210138', N'0180100631/0180100631B前板', N'0180100455/0180100439', N'DC51D热锌板,厚度1.5mm', N'0180100631及0180100631B前板加强件', N'非招标项目', N'L220010', N'连续模', N'1', N'100000', N'30天', N'10', N'瑞利杰', N'4.0000', N'2.4000', N'1.6000', N'2.5500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'160133', N'4462', N'202207210143', N'0180100630前板', N'0180100374', N'DC51D热锌板,厚度1.5mm', N'0180100630前板加强件', N'非招标项目', N'L220011', N'连续模', N'1', N'50000', N'30天', N'10', N'瑞利杰', N'3.4000', N'2.1000', N'1.3000', N'2.5500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4463', N'202207250051', N'200001319-07  200001319-08', N'后横梁加强板左
后横梁加强板右', N'后横梁加强板左
后横梁加强板右', N'200001319-07  200001319-08', N'001', N'M220068', N'工程模', N'4', N'2000', N'8.30', N'200', N'瑞利杰', N'13.2000', N'13.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4464', N'202207250052', N'200001319-09  200001319-10', N'束杆支架左右', N'束杆支架左右', N'200001319-09  200001319-10', N'001', N'M220069', N'连续模', N'1', N'2000', N' 8.30', N'200', N'瑞利杰', N'16.1000', N'16.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4465', N'202207250053', N'200001319-11  200001319-12', N'前上控制臂前支架左右', N'前上控制臂前支架左右', N'200001319-11  200001319-12', N'001', N'M220070', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'9.3000', N'9.3000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4466', N'202207250055', N'200001319-13 200001319-14', N'前上控制臂后支架左右', N'前上控制臂后支架左右', N'200001319-13 200001319-14', N'001', N'M220071', N'工程模', N'4', N'2000', N'8.30', N'200', N'瑞利杰', N'9.8000', N'9.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4467', N'202207250056', N'200001319-15 200001319-16', N'前下控制臂加强板左右', N'前下控制臂加强板左右', N'200001319-15 200001319-16', N'001', N'M220072', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'6.1000', N'6.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4468', N'202207250057', N'200001319-17 200001319-18', N'前下控制臂前支架左 右', N'前下控制臂前支架左 右', N'200001319-17 200001319-18', N'001', N'M220073', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'9.2000', N'9.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4469', N'202207250058', N'200001319-19 200001319-20', N'前下控制臂后支架左 右', N'前下控制臂后支架左 右', N'200001319-19 200001319-20', N'001', N'M220074', N'工程模', N'4', N'2000', N'8.30', N'200', N'瑞利杰', N'10.7000', N'10.7000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4470', N'202207250059', N'200001319-21 200001319-22', N'后上控制臂前支架左 右', N'后上控制臂前支架左 右', N'200001319-21 200001319-22', N'001', N'M220075', N'工程模', N'4', N'2000', N'8.30', N'200', N'瑞利杰', N'9.1000', N'9.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4471', N'202207250060', N'200001319-23 200001319-24', N'后上控制臂后支架左 右', N'后上控制臂后支架左 右', N'200001319-23 200001319-24', N'001', N'M220076', N'工程模', N'4', N'2000', N'8.30', N'200', N'瑞利杰', N'8.8000', N'8.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4472', N'202207250061', N'200001319-25 200001319-26', N'稳定杆支架左 右', N'稳定杆支架左 右', N'200001319-25 200001319-26', N'001', N'M220077', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'27.9000', N'27.9000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4473', N'202207250062', N'200001319-27 200001319-28', N'前悬置前支架左 右', N'前悬置前支架左 右', N'200001319-27 200001319-28', N'001', N'M220078', N'工程模', N'4', N'2000', N'8.30', N'200', N'瑞利杰', N'16.3000', N'16.3000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4474', N'202207250063', N'200001319-29', N'高压线支架', N'高压线支架', N'200001319-29', N'001', N'M220079', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'4.8000', N'4.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4475', N'202207250064', N'200001319-30', N'IBC支架1', N'IBC支架1', N'200001319-30', N'001', N'M220080', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'3.0000', N'3.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4476', N'202207250065', N'200001319-31', N'IBC支架2', N'IBC支架2', N'200001319-31', N'001', N'M220081', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'4.2000', N'4.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4477', N'202207250066', N'200001319-32', N'IBC支架3', N'IBC支架3', N'200001319-32', N'001', N'M220082', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'4.2000', N'4.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4478', N'202207250067', N'200001319-33', N'IBC支架4', N'IBC支架4', N'200001319-33', N'001', N'M220083', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'4.2000', N'4.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'161723', N'4479', N'202207250068', N'200001319-34', N'IBC支架5', N'IBC支架5', N'200001319-34', N'001', N'M220084', N'连续模', N'1', N'2000', N'8.30', N'200', N'瑞利杰', N'3.1000', N'3.1000', N'0.0000', NULL, N'现合计金额为160.1万，原总报价为160万，此单价由3.2改为3.1')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'162613', N'4480', N'202208020049', N'3908A', N'H7D03908A', N'H7D03908A', N'水泵支架', N'无', N'M220086', N'连续模', N'1', N'10000000', N'8.23', N'200', N'瑞利杰', N'8.3000', N'5.0000', N'3.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'163370', N'4481', N'202208030085', N'轴承座', N'X04030561', N'轴承座', N'轴承座', N'/', N'M220087', N'工程模', N'4', N'100000', N'T+30', N'50', N'待定', N'3.4000', N'3.0000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'163740', N'4482', N'202208050062', N'H88S', N'1303021', N'RSAG8.038.9388', N'音频板支架', N'BID20220728001', N'M220088', N'工程模', N'2', N'6000', N'8.28', N'6', N'瑞利杰', N'2.6000', N'2.1000', N'0.5000', N'1.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'163747', N'4483', N'202208050064', N'HZ55A56E', N'1209657', N'RSAG8.038.7112', N'壁挂支架', N'在产品', N'M220089', N'连续模', N'1', N'150万', N'8.28', N'10', N'瑞利杰', N'10.5000', N'6.3000', N'4.2000', N'0.5000', N'因计划量增大，RLJ提效改善免费开模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'164603', N'4484', N'202208100030', N'100L9KE', N'1301558', N'RSSAG8.038.9364', N'屏蔽罩支架', N'BID20220726006', N'M220090', N'连续模', N'1', N'10000', N'9.2', N'10', N'瑞利杰', N'4.0000', N'3.5000', N'0.5000', N'1.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'165236', N'4485', N'202208130039', N'2T1M7-00006 ', N'2T1M7-00006 ', N'2T1M7-00006 ', N'2T1M7-00006 ', N'2T1M7-00006 ', N'M220091', N'工程模', N'6', N'20000', N'9/30', N'5', N'瑞利杰', N'0.0000', N'6.9000', N'-6.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168413', N'4486', N'202208250028', N'65U70KEVS', N'1303894', N'RSAG8.038.9411', N'底座转接支架', N'BID20220822004', N'M220092', N'连续模+工程模', N'2', N'43.3万', N'9月15日', N'10', N'瑞利杰', N'8.0000', N'14.9000', N'-6.9000', N'7.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168413', N'4487', N'202208250043', N'65U70KEVS', N'1304000', N'RSAG8.038.9413', N'金属支架', N'BID20220822004', N'M220093', N'连续模', N'1', N'3万', N'9月15日', N'10', N'瑞利杰', N'4.8000', N'6.7000', N'-1.9000', N'0.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168639', N'4488', N'202208260023', N'SC-428', N'2288265', N'2288265', N'冷凝器风道挡板', N'IMJ6370010015D2208000011', N'M220094', N'工程模', N'2', N'1', N'9.15', N'10', N'客户', N'3.6000', N'2.8000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168639', N'4489', N'202208260027', N'SC-428', N'2288106', N'2288106', N'冷凝器风道挡板', N'IMJ6370010015D2208000011', N'M220095', N'工程模', N'3', N'1', N'9.15', N'10', N'客户', N'7.5000', N'7.8000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168639', N'4490', N'202208260028', N'SC-428', N'2288088', N'2288088', N'底部左侧板', N'IMJ6370010015D2208000011', N'M220096', N'工程模', N'3', N'1', N'9.15', N'10', N'客户', N'3.0000', N'3.7000', N'-0.7000', NULL, N'左墙板P2 P3 共用右墙板的P3 P4做局部镶件快换换版生产')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168639', N'4491', N'202208260036', N'SC-428', N'2288121', N'2288121', N'底部右侧板', N'IMJ6370010015D2208000011', N'M220097', N'工程模', N'4', N'1', N'9.15', N'10', N'客户', N'14.7000', N'13.9000', N'0.8000', NULL, N'左墙板P2 P3 共用右墙板的P3 P4做局部镶件快换换版生产')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168639', N'4492', N'202208260037', N'SC-428', N'2288123', N'2288123', N'底部加强铁（左）', N'IMJ6370010015D2208000011', N'M220098', N'工程模', N'4', N'1', N'9.15', N'10', N'客户', N'8.0000', N'11.3000', N'-3.3000', NULL, N'左右件P2 P3 P4 共模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'168639', N'4493', N'202208260038', N'SC-428', N'2288129', N'2288129', N'底部加强铁（右）', N'IMJ6370010015D2208000011', N'M220099', N'工程模', N'4', N'1', N'9.15', N'10', N'客户', N'3.0000', N'3.1000', N'-0.1000', NULL, N'左右件P2 P3 P4 共模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'169928', N'4494', N'202209020005', N'天池项目BCD-505', N'2281656', N'2281656', N'加强铁', N'ZB220826048', N'M220100', N'工程模', N'2', N'1', N'9.29', N'10', N'客户', N'1.9000', N'1.9000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'169928', N'4495', N'202209020018', N'天池项目BCD-505', N'22888695', N'2288695', N'接水槽', N'ZB220826048', N'M220101', N'工程模', N'5', N'1', N'9.29', N'10', N'客户', N'8.6500', N'9.1000', N'-0.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'169928', N'4496', N'202209020019', N'天池项目BCD-505', N'2288722', N'2288722', N'压缩机支撑板', N'ZB220826048', N'M220102', N'工程模', N'4', N'1', N'9.29', N'10', N'客户', N'15.4000', N'16.2000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'169928', N'4497', N'202209020020', N'天池项目BCD-505', N'2249070', N'2249070', N'加强衬板', N'ZB220826048', N'M220103', N'连续模', N'1', N'1', N'9.29', N'10', N'客户', N'2.8000', N'2.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'169928', N'4498', N'202209020021', N'天池项目BCD-505', N'2278438', N'2278438', N'限位块', N'ZB220826048', N'M220104', N'连续模', N'1', N'1', N'9.29', N'10', N'客户', N'1.9000', N'1.9000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'169928', N'4499', N'202209020022', N'天池项目BCD-505', N'2288443', N'2288443', N'U壳冲模', N'ZB220826048', N'M220105', N'工程模', N'1', N'1', N'9.29', N'10', N'客户', N'4.5000', N'4.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'176623', N'5494', N'202209190045', N'SC/SR- 700W', N'2293 184', N'L01080 345', N'上铰链部 件', N'IMJ6370010015D2209000009-001', N'M220106', N'工程模', N'3', N'1', N'10月15日', N'10', N'客户', N'3.0000', N'3.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'176623', N'5495', N'202209190046', N'SC/SR- 700W', N'2293 457', N'L04051 838', N'加强铁', N'IMJ6370010015D2209000009-002', N'M220107', N'工程模', N'2', N'1', N'10月15日', N'10', N'客户', N'1.6000', N'1.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'177115', N'5496', N'202209220011', N'55A51HEVS', N'1303727', N'RSAG8.038.9291-02', N'底座转接支架', N'BID20220830005-10', N'M220108', N'连续模', N'1', N'372万', N'10月15日', N'10', N'瑞利杰', N'11.0000', N'10.1000', N'0.9000', N'0.8500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'178535', N'5497', N'202209280060', N'BD-190 W', N'L04051 798', N'2279 208', N'加强铁', N'IMJ6370020020D2208000008-001', N'M220109', N'工程模', N'2', N'1', N'10.25', N'10', N'客户', N'6.1000', N'3.9000', N'2.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'181601', N'5498', N'202210120065', N' 75Z970M', N'1305138', N'RSAG8.038.9463', N'上盖', N'派生', N'M220111', N'工程模', N'3', N'5000', N'11月5号', N'10', N'瑞利杰', N'4.3000', N'3.8000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'181601', N'5499', N'202210120066', N' 75Z970M', N'1305138', N'RSAG8.038.9463', N'下支架', N'派生', N'M220112', N'工程模', N'6', N'5000', N'11月5号', N'10', N'瑞利杰', N'2.0000', N'2.0000', N'0.0000', NULL, N'两个件组合交货，设变费和新开模一共6.3万')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'181625', N'5500', N'202210120075', N'BCD-275W', N'2281812', N'2281812', N'加强铁', N'ZB220818024', N'M220110', N'连续模', N'1', N'1', N'11月5号', N'10', N'客户', N'4.5000', N'2.6000', N'1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'184656', N'5501', N'202210310067', N'SC800', N'2249362', N'L01080326', N'上铰链加强铁', N'免招标', N'M220113', N'工程模', N'3', N'1', N'11月25号', N'10', N'客户', N'6.5000', N'3.0000', N'3.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'185939', N'5502', N'202211100053', N'7957-7958', N'7957-7958', N'7957-7958', N'7957-7958', N'7957-7958', N'M220114', N'连续模', N'1', N'1', N'11月25号', N'10', N'客户', N'14.0000', N'14.6000', N'-0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186668', N'5503', N'202211180035', N'W5H', N'1462314', N'风机板', N'风机板', N'20221108', N'M220121', N'工程模', N'3', N'/', N'30', N'10', N'待定', N'5.6000', N'5.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186668', N'5504', N'202211180036', N'W5H', N'1567532', N'特空 
端板', N'特空 端板', N'20221108', N'M220122', N'工程模', N'3', N'/', N'30', N'10', N'待定', N'4.6000', N'4.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186669', N'5505', N'202211180038', N'W4A', N'2301023', N'底座脚', N'底座脚', N'20221118', N'M220115', N'连续模', N'1', N'/', N'35', N'10', N'待定', N'8.0000', N'8.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186669', N'5506', N'202211180039', N'W4A', N'2301048', N'电机支架（立柱）', N'电机支架（立柱）', N'20221118', N'M220116', N'工程模', N'3', N'/', N'35', N'10', N'待定', N'5.0000', N'5.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186669', N'5507', N'202211180040', N'W4A', N'2301268', N'电机支架（顶板）', N'电机支架（顶板）', N'20221118', N'M220117', N'工程模', N'7', N'/', N'35', N'10', N'待定', N'12.0000', N'12.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186669', N'5508', N'202211180041', N'W4A', N'2301052', N'左端板3P', N'左端板3P', N'20221118', N'M220118', N'连续模', N'1', N'/', N'35', N'10', N'待定', N'7.0000', N'7.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186669', N'5509', N'202211180042', N'W4A', N'2301053', N'右端板3P', N'右端板3P', N'20221118', N'M220119', N'连续模', N'1', N'/', N'35', N'10', N'待定', N'10.0000', N'10.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186669', N'5510', N'202211180043', N'W4A', N'2301269', N'截止阀安装板', N'截止阀安装板', N'20221118', N'M220120', N'工程模', N'6', N'/', N'35', N'10', N'待定', N'5.6000', N'5.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'186909', N'5511', N'202211210101', N'4J1G', N'1305799', N'RSAG8.038.8494-01', N'铁支架', N'邮件', N'M220123', N'工程模', N'6', N'10000', N'35', N'10', N'瑞利杰', N'17.5000', N'10.6200', N'6.8800', N'16.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'187724', N'5512', N'202211290091', N'H7C04055A', N'H7C04055A', N'H7C04055A', N'电器盒盖', N'1', N'M220124', N'连续模', N'1', N'270000', N'12', N'10', N'客户', N'6.3000', N'6.3000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188655', N'5513', N'202212090067', N'Progressive 금형 1*1', N'BRKT BTM CLIP', N'BRKT BTM CLIP', N'BRKT BTM CLIP', N'BRKT BTM CLIP', N'M220125', N'连续模', N'1', N'100', N'2023.01.15', N'100', N'新兴', N'7.5000', N'3.8000', N'3.7000', NULL, N'1*1*1')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188655', N'5514', N'202212090068', N'Family 금형 1*2', N'MTG BRKT LH', N'MTG BRKT LH', N'MTG BRKT LH', N'MTG BRKT LH', N'M220126', N'连续模', N'1', N'100', N'2023.01.15', N'100', N'新兴', N'9.5000', N'4.3000', N'5.2000', NULL, N'1*2*1')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188655', N'5515', N'202212090069', N'铆接模', N'铆接模', N'铆接模', N'铆接模', N'铆接模', N'M220127', N'工程模', N'1', N'100', N'2023.01.15', N'100', N'新兴', N'0.0000', N'1.5000', N'-1.5000', NULL, N'与BRKT BTM CLIP为铆接模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188795', N'5516', N'202212120033', N'86WR320', N'1307960', N'RSAG8.038.9537', N'音视频转接支架', N'BID20221209002', N'M220132', N'工程模', N'6', N'15000', N'2023年1月10号', N'10', N'瑞利杰', N'16.0000', N'12.1200', N'3.8800', N'11.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188795', N'5517', N'202212120034', N'86WR320', N'1307954', N'RSAG8.038.9536', N'音视频转接支架', N'BID20221209002', N'M220133', N'工程模', N'4', N'15000', N'2023年1月10号', N'10', N'瑞利杰', N'7.5000', N'4.6900', N'2.8100', N'6.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188796', N'5518', N'202212120036', N'50U66GAVT', N'1307397', N'RSAG8.038.9514', N'钣金件支架', N'BID20221130003', N'M220128', N'连续模', N'1', N'384000', N'12月30号', N'10', N'客户', N'9.8000', N'5.0000', N'4.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188796', N'5519', N'202212120037', N'50U66GAVT', N'1307398', N'RSAG8.038.9515', N'钣金件支架', N'BID20221130003', N'M220129', N'工程模', N'4', N'384000', N'12月30号', N'10', N'客户', N'14.8000', N'8.4900', N'6.3100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188796', N'5520', N'202212120038', N'50U66GAVT', N'1307399', N'RSAG8.038.9516', N'钣金件支架', N'BID20221130003', N'M220130', N'工程模', N'3', N'384000', N'12月30号', N'10', N'客户', N'12.2000', N'5.1300', N'7.0700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'188796', N'5521', N'202212120039', N'75E3H', N'1307324', N'RSAG8.038.9510', N'座连接支架', N'BID20221130003', N'M220131', N'连续模', N'1', N'500000', N'12月30号', N'10', N'客户', N'15.2000', N'17.2000', N'-2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190029', N'5522', N'202212300025', N'75U7K', N'338006-012', N'RSAG6.150.1571-1
L
RSAG6.150.1571-2
L', N'固定在墙上的左支架组件', N'BID20221214001', N'M230001', N'连续模', N'1', N'100000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'28.8600', N'13.1000', N'15.7600', N'12.2600', N'RSAG6.150.1571-2L与RSAG6.150.1572-  R共用组合件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190029', N'5523', N'202212300023', N'75U7K', N'338007-0120
', N'RSAG6.150.1572-1
R', N'固定在墙上的右支架组件', N'BID20221214001', N'M230002', N'连续模', N'1', N'100000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'28.8600', N'13.1000', N'15.7600', N'12.2600', N'与RSAG6.150.1572-2R 组合件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190029', N'5524', N'202212300024', N'75U7K', N'338007-0120', N'RSAG6.150.1572-2
R', N'固定在墙上的右支架组件', N'BID20221214001', N'M230003', N'连续模', N'1', N'100000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'2.5000', N'-2.5000', NULL, N'与RSAG6.150.1572-1R组合件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190029', N'5525', N'202212300022', N'75U7K', N'1308172', N'金属支架\RSAG8.038.9550\中性\ROH
', N'金属支架', N'BID20221214001', N'M230004', N'连续模', N'1', N'200000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'5.5000', N'2.1000', N'3.4000', N'6.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190029', N'5526', N'202212300021', N'75U7K', N'1308173', N'金属支架\RSAG8.038.9551\中性\ROH
', N'金属支架', N'BID20221214001', N'M230005', N'工程模', N'2', N'20000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'16.2500', N'7.5000', N'8.7500', N'12.9600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190029', N'5528', N'202212300020', N'75U7K', N'1308174', N'金属支架\RSAG8.038.9552\中性\ROH', N'金属支架', N'BID20221214001', N'M230006', N'连续模', N'1', N'20000', N'D+25', N'根据客户要求提供', N'瑞利杰', N'2.4000', N'0.0000', N'2.4000', N'3.7600', N'此冲压件外购')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190557', N'5529', N'202301070021', N'C22021601', N'C22021601', N'RSAG8.038.4715 ', N'壁挂小支架', N'邮件招标', N'M230007', N'连续模', N'1', N'1', N'2023/02/05', N'根据客户要求提供', N'客户', N'11.0000', N'10.4000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190557', N'5530', N'202301070022', N'C22021701', N'C22021701', N'门壳', N'门壳', N'邮件招标', N'M230008', N'工程模', N'3', N'1', N'2023/02/05', N'根据客户要求提供', N'客户', N'6.5000', N'6.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190946', N'5531', N'202301140022', N'302R703040_02', N'302R703040_02', N'302R703040_02', N'302R703040_02', N'邮件招标', N'M230013', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'0.9850', N'-0.9850', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190946', N'5532', N'202301140023', N'02R721490_01', N'302R721490_01', N'02R721490_01', N'02R721490_01', N'邮件招标', N'M230014', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'0.1200', N'-0.1200', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190976', N'5533', N'202301140055', N'H7B10966A', N'H7B10966A', N'底盘', N'底盘', N'MJ-23003外销海信牌10-16kw整体式项目A类钣金-包2', N'M230009', N'工程模', N'5', N'1', N'待定', N'根据客户要求提供', N'客户', N'15.4000', N'23.7000', N'-8.3000', NULL, N'设计先进行暂时不购买材料此单业务无提成')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190976', N'5534', N'202301140056', N'H7B10964A', N'H7B10964A', N'支架', N'支架', N'MJ-23003外销海信牌10-16kw整体式项目A类钣金-包2', N'M230010', N'工程模', N'7', N'1', N'待定', N'根据客户要求提供', N'客户', N'22.1200', N'34.5000', N'-12.3800', NULL, N'设计先进行暂时不购买材料此单业务无提成')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190976', N'5535', N'202301140057', N'H7A08679A', N'H7A08679A', N'右侧盖', N'右侧盖', N'MJ-23003外销海信牌10-16kw整体式项目A类钣金-包2', N'M230011', N'工程模', N'6', N'1', N'待定', N'根据客户要求提供', N'客户', N'27.5360', N'43.9000', N'-16.3640', NULL, N'设计先进行暂时不购买材料此单业务无提成')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'190976', N'5536', N'202301140058', N'H7A08676A', N'H7A08676A', N'后盖板', N'后盖板', N'MJ-23003外销海信牌10-16kw整体式项目A类钣金-包2', N'M230012', N'工程模', N'5', N'1', N'待定', N'根据客户要求提供', N'客户', N'19.9440', N'31.7000', N'-11.7560', NULL, N'设计先进行暂时不购买材料此单业务无提成')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191334', N'5537', N'202301290004', N'60L', N'2312589
2312590', N'X04010517
X04010518', N'加强件左上加强件右上', N'邮件招标', N'M230018', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'20.0000', N'18.7000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191334', N'5538', N'202301290005', N'60L', N'2312591
2312592', N'X04010519
X04010520', N'加强件左下加强件右上', N'邮件招标', N'M230019', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'25.0000', N'22.1000', N'2.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191382', N'5539', N'202301290025', N'VL5K', N'1309662', N'金属支架\RSAG8.038.9586\中性\ROH
', N'金属支架', N'BID20230116001', N'M230015', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'10.0000', N'6.1000', N'3.9000', N'7.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191382', N'5540', N'202301290026', N'VL5K', N'1309638', N'金属支架\RSAG8.038.9583\中性\ROH
', N'金属支架', N'BID20230116001', N'M230016', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'7.8000', N'3.3000', N'4.5000', N'8.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191382', N'5541', N'202301290027', N'100E8K', N'1308322', N'金属支架\RSAG8.038.9559\中性\ROH
', N'金属支架', N'BID20230116001', N'M230017', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'6.0000', N'2.6000', N'3.4000', N'1.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5542', N'202301300036', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRC09245', N'BRACKET-ENGINE MANAGEMENT', N'前轮罩左', N'邮件招标', N'M230020', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'4.8500', NULL, N'4.8500', NULL, N'此项目外协制作模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5543', N'202301300045', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRY62079', N'BRACKET-F/FDR FRT', N'前轮罩左', N'邮件招标', N'M230021', N'工程模', N'5', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.3500', NULL, N'7.3500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5544', N'202301300046', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU01341', N'REINFORCEMENT-FRT W/H PNL', N'前轮罩左', N'邮件招标', N'M230022', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.6300', NULL, N'7.6300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5545', N'202301300047', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU01338', N'REINFORCEMENT-FRT W/H PNL', N'前轮罩左', N'邮件招标', N'M230023', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.6300', NULL, N'7.6300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5546', N'202301300072', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU01334
BRU01387', N'REINFORCEMENT-FRT W/H PNL LWR', N'前轮罩左', N'邮件招标', N'M230024', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.7600', NULL, N'7.7600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5547', N'202301300073', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU17951
BRU17970', N'BRACKET-F/FDR FRT', N'前轮罩左', N'邮件招标', N'M230025', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.5800', NULL, N'7.5800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5548', N'202301300049', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU02720', N'EXTENSION-FRT W/H PNL', N'前轮罩左', N'邮件招标', N'M230026', N'工程模', N'5', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'12.3100', NULL, N'12.3100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5549', N'202301300050', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU09983', N'BRACE-FRT W/H PNL RR', N'前轮罩左', N'邮件招标', N'M230027', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'6.6200', NULL, N'6.6200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5550', N'202301300051', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BQA93356', N'BRACE-FRT W/H PNL RR', N'前轮罩左', N'邮件招标', N'M230028', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.1100', NULL, N'5.1100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5551', N'202301300052', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BQA92033', N'BRACE-FRT W/H PNL', N'前轮罩左', N'邮件招标', N'M230029', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'14.3200', NULL, N'14.3200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5552', N'202301300074', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRR54864
BRR54862', N'RAIL-FRT W/H PNL UPR INR SI
RAIL-FRT W/H PNL UPR I', N'前轮罩左', N'邮件招标', N'M230030', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'待定', N'17.6900', NULL, N'17.6900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5553', N'202301300053', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRR71466', N'BRACKET-HDLP HSG', N'前轮罩左', N'邮件招标', N'M230031', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'3.8800', NULL, N'3.8800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5554', N'202301300054', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRC09395', N'BRACKET-ENGINE MANAGEMENT', N'前轮罩左', N'邮件招标', N'M230032', N'工程模', N'2', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'2.9800', NULL, N'2.9800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5555', N'202301300055', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRR00486', N'REINFORCEMENT-FRT W/H PNL UPER', N'前轮罩左', N'邮件招标', N'M230033', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.1200', NULL, N'5.1200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5556', N'202301300056', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BQA77835', N'BRACKET-UEC', N'前轮罩左', N'邮件招标', N'M230034', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.2700', NULL, N'5.2700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5557', N'202301300057', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BQF68565', N'BRACKET-PLNM UPR PNL', N'前轮罩左', N'邮件招标', N'M230035', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.6900', NULL, N'7.6900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5558', N'202301300058', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BQF57718', N'SUPPORT-WSW TRANS', N'前轮罩左', N'邮件招标', N'M230036', N'工程模', N'5', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'8.2300', NULL, N'8.2300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5559', N'202301300059', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BQA79813', N'BRACKET-UEC', N'前轮罩左', N'邮件招标', N'M230037', N'工程模', N'2', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'3.4500', NULL, N'3.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5560', N'202301300076', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU09982
BRU10006', N'BRACKET-DA PNL
BRACKET-DA PNL', N'前轮罩左', N'邮件招标', N'M230038', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'6.1800', NULL, N'6.1800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5561', N'202301300060', N'BRY60303PANEL ASM-FRT W/H,LH前轮罩左', N'BRU09981', N'BRACKET-WSW MOT', N'前轮罩左', N'邮件招标', N'M230039', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.3100', NULL, N'5.3100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5562', N'202301300061', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRU01439', N'REINFORCEMENT-FRT W/H PNL', N'前轮罩左', N'邮件招标', N'M230040', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'1.9900', NULL, N'1.9900', NULL, N'P1-P3与BRU01341合模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5563', N'202301300062', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRU01422', N'REINFORCEMENT-FRT W/H PNL', N'前轮罩右', N'邮件招标', N'M230041', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'1.9900', NULL, N'1.9900', NULL, N'P1-P3与BRU01338合模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5564', N'202301300063', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRU02727', N'EXTENSION-FRT W/H PNL(RR)', N'前轮罩右', N'邮件招标', N'M230042', N'工程模', N'5', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'9.1600', NULL, N'9.1600', NULL, N'OP05与BRU02720共用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5565', N'202301300064', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRU10000', N'BRACE-FRT W/H PNL RR', N'前轮罩右', N'邮件招标', N'M230043', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'6.6100', NULL, N'6.6100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5566', N'202301300065', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BQF02815', N'BRACE-FRT W/H PNL RR', N'前轮罩右', N'邮件招标', N'M230044', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.1100', NULL, N'5.1100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5567', N'202301300066', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRU10003', N'BRACE-FRT W/H PNL', N'前轮罩右', N'邮件招标', N'M230045', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'2.7900', NULL, N'2.7900', NULL, N'P1-P3与BQA92033合模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5568', N'202301300067', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRR54879', N'BRACKET-HDLP HSG', N'前轮罩右', N'邮件招标', N'M230046', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'2.4600', NULL, N'2.4600', NULL, N'OP05与BRR71466共用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5569', N'202301300068', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRR01645', N'REINFORCEMENT-FRT W/H PNL UPER', N'前轮罩右', N'邮件招标', N'M230047', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'2.7900', NULL, N'2.7900', NULL, N'OP05与BRR00486共用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5570', N'202301300069', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BQF68671', N'BRACE-FRT W/H PNL P/T MT(RH)', N'前轮罩右', N'邮件招标', N'M230048', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'1.9700', NULL, N'1.9700', NULL, N'P1-P3与BQF68565合模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5571', N'202301300070', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRU09996', N'BRACKET-INT AIR DUCT', N'前轮罩右', N'邮件招标', N'M230049', N'工程模', N'5', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.9500', NULL, N'7.9500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5572', N'202301300071', N'BRY60305PANEL ASM-FRT W/H,RH前轮罩右', N'BRY62078', N'BRACKET-F/FDR FRT', N'前轮罩右', N'邮件招标', N'M230050', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'6.2200', NULL, N'6.2200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5573', N'202301310005', N'26204886BAR ASM-FLR PNL #4 CR地板梁', N'26204887
', N'BAR-FLR PNL #4 CR', N'地板梁', N'邮件招标', N'M230051', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'32.2000', NULL, N'32.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5574', N'202301310006', N'26204886BAR ASM-FLR PNL #4 CR地板梁', N'26684229
', N'BRACKET', N'地板梁', N'邮件招标', N'M230052', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.8100', NULL, N'5.8100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5575', N'202301310007', N'26204886BAR ASM-FLR PNL #4 CR地板梁', N'26697918', N'BRACKET', N'地板梁', N'邮件招标', N'M230053', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.8100', NULL, N'5.8100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5576', N'202301310008', N'26204886BAR ASM-FLR PNL #4 CR地板梁', N'26684228', N'BRACKET', N'地板梁', N'邮件招标', N'M230054', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'4.3100', NULL, N'4.3100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5577', N'202301310009', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26204893', N'BAR-FLR PNL #6 CR', N'地板梁', N'邮件招标', N'M230055', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'19.4800', NULL, N'19.4800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5578', N'202301310010', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26262395', N'BRACKET-SPA WHL CARR', N'地板梁', N'邮件招标', N'M230056', N'工程模', N'5', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'12.3500', NULL, N'12.3500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5579', N'202301310011', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26262400', N'26262400', N'地板梁', N'邮件招标', N'M230057', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'6.4400', NULL, N'6.4400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5580', N'202301310012', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26262399', N'BRACKET-R/SEAT RR', N'地板梁', N'邮件招标', N'M230058', N'工程模', N'5', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'10.5300', NULL, N'10.5300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5581', N'202301310013', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26204877', N'BRACKET-R/SEAT RR', N'地板梁', N'邮件招标', N'M230059', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'7.2400', NULL, N'7.2400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5582', N'202301310014', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26262398', N'26262398', N'地板梁', N'邮件招标', N'M230060', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'4.2200', NULL, N'4.2200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5583', N'202301310015', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'BRU01989', N'BULKHELD', N'地板梁', N'邮件招标', N'M230061', N'工程模', N'2', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'2.8000', NULL, N'2.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5584', N'202301310016', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26262382', N'BAR-FLR PNL #5 CR', N'地板梁', N'邮件招标', N'M230062', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'16.7500', NULL, N'16.7500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5585', N'202301310017', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26262384', N'BRACKET-R/SEAT FRT', N'地板梁', N'邮件招标', N'M230063', N'工程模', N'2', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'3.2700', NULL, N'3.2700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5586', N'202301310018', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26262383', N'26262383', N'地板梁', N'邮件招标', N'M230064', N'工程模', N'2', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'3.7400', NULL, N'3.7400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5587', N'202301310019', N'26262416BAR ASM-FLR PNL #5 CR地板梁', N'26204881', N'BRACKET-R/SEAT FRT', N'地板梁', N'邮件招标', N'M230065', N'工程模', N'2', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'2.9400', NULL, N'2.9400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5588', N'202301310020', N'26428353BAR ASM-FLR PNL RR CR地板梁', N'BRU66451', N'BAR-FLR PNL RR CR', N'地板梁', N'邮件招标', N'M230066', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'30.1800', NULL, N'30.1800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5589', N'202301310021', N'26428353BAR ASM-FLR PNL RR CR地板梁', N'26684227', N'REAR DAMPER FOR S4 CAR B NB', N'地板梁', N'邮件招标', N'M230067', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'5.8400', NULL, N'5.8400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5590', N'202301310022', N'26428353BAR ASM-FLR PNL RR CR地板梁', N'26684226', N'REAR DAMPER FOR S4 CAR B NB', N'地板梁', N'邮件招标', N'M230068', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'4.9700', NULL, N'4.9700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5591', N'202301310023', N'26428353BAR ASM-FLR PNL RR CR地板梁', N'26204897', N'BRACKET-SPA WHL STOW TRAY', N'地板梁', N'邮件招标', N'M230069', N'工程模', N'3', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'4.5200', NULL, N'4.5200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191501', N'5592', N'202301310024', N'26428353BAR ASM-FLR PNL RR CR地板梁', N'26204898', N'BRACKET-SPA WHL STOW TRAY', N'地板梁', N'邮件招标', N'M230070', N'工程模', N'4', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'8.6000', NULL, N'8.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191816', N'5593', N'202302040008', N'88L8K', N'1309890', N'RSAG8.038.9602
08-电源板支架', N'电源板支架', N'BID20230128003', N'M230074', N'工程模', N'5', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'18.0000', N'9.0000', N'9.0000', N'13.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191816', N'5594', N'202302040009', N'88L8K', N'1309891', N'RSAG8.038.9603
09-TV板支架', N'TV板支架', N'BID20230128003', N'M230075', N'工程模', N'6', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'15.5000', N'7.8000', N'7.7000', N'5.8000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191816', N'5595', N'202302040010', N'88L8K', N'1309893', N'RSAG8.038.9605
12-DMD屏蔽罩', N'屏蔽罩', N'BID20230128003', N'M230076', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.8000', N'2.1000', N'2.7000', N'1.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191816', N'5596', N'202302040011', N'88L8K', N'1309978', N'RSAG8.038.9611
13-风扇支架', N'风扇支架', N'BID20230128003', N'M230077', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.8000', N'1.9000', N'1.9000', N'2.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191816', N'5597', N'202302040012', N'88L8K', N'1309895', N'RSAG8.038.9606
25-EMC-TV支架', N'TV支架', N'BID20230128003', N'M230078', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.6000', N'2.3000', N'2.3000', N'1.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191816', N'5598', N'202302040013', N'88L8K', N'1309896', N'RSAG8.038.9607
11-显示板支架', N'显示板支架', N'BID20230128003', N'M230079', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'10.1000', N'5.1000', N'5.0000', N'5.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191930', N'5599', NULL, N'JC61-06737A', NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191992', N'5600', N'202302070009', N'30C0D19060_01', N'30C0D19060_01', N'221212170858', N'30C0D19060_01', N'邮件招标', N'M230071', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'0.4400', N'-0.4400', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191992', N'5601', N'202302070010', N'30C0D19140_01', N'30C0D19140_01', N'221212172000', N'30C0D19140_01', N'邮件招标', N'M230072', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'0.2300', N'-0.2300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'191992', N'5602', N'202302070011', N'30C0D19160_01', N'30C0D19160_01', N'221212172225', N'30C0D19160_01', N'邮件招标', N'M230073', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'0.2300', N'-0.2300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192204', N'5603', N'202302100005', N'88L8K', N'1309980', N'RSAG8.038.9613
15-驱动板 屏蔽罩', N'屏蔽罩', N'客户沟通内定BID20230201002', N'M230080', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.6000', N'2.6000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192204', N'5604', N'202302100006', N'88L8K', N'1309979', N'RSAG8.038.9612
16-驱动板 支架', N'驱动板 支架', N'客户沟通内定BID20230201002', N'M230081', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.6000', N'2.2000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192204', N'5605', N'202302100007', N'88L8K', N'1310052', N'RSAG8.038.9617
17-IO端子板支架', N'端子板支架', N'客户沟通内定BID20230201002', N'M230082', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.2000', N'2.4000', N'1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192204', N'5606', N'202302100008', N'88L8K', N'1310033', N'RSAG8.038.9615
emc_power-bottom_支架', N'支架', N'客户沟通内定BID20230201002', N'M230083', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.3000', N'2.0000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192204', N'5607', N'202302100009', N'88L8K', N'1310008', N'RSAG8.038.9614
27-音响静电支架', N'音响静电支架', N'客户沟通内定BID20230201002', N'M230084', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.0000', N'1.6000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192204', N'5608', N'202302100010', N'88L8K', N'1310262', N'RSAG8.038.9620
 -音响静电支架
emc-front-2', N'音响静电支架emc-front-2', N'客户沟通内定BID20230201002', N'M230085', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.0000', N'1.6000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192266', N'5609', N'202302110006', N'H7C09367A', N'H7C09367A', N'C23000101', N'电机支架S', N'邮件招标', N'M230086', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'11.5000', NULL, N'11.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192266', N'5610', N'202302110007', N'H7C09367A', N'H7C09367A', N'C23000201', N'电机支架S', N'邮件招标', N'M230087', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'11.5000', NULL, N'11.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192445', N'5611', N'202302150001', N'BCD-338', N'B04041372', N'
IMJ6370020006D2211000020-001', N'后背板', N'邮件招标', N'M230088', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.8000', N'2.8000', N'2.0000', NULL, N'P1修改 P2新制')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192768', N'5612', N'202302210009', N'98U8H', N'1309935', N'RSAG8.038.9610', N' 支架', N'邮件招标', N'M230089', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.0000', N'3.7000', N'0.3000', N'4.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192794', N'5613', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192795', N'5614', N'202302210040', N'H7B02181A', N'H7B02181A', N'H7B02181A', N'H7B02181A', N'MJ-23016-2023年第一二批备份模-A类钣金', N'M230090', N'工程模', N'4', N'1', N'D+35', N'根据客户要求提供', N'客户', N'20.2000', N'24.0000', N'-3.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192795', N'5615', N'202302210041', N'H7B05555A', N'H7B05555A', N'H7B05555A', N'H7B05555A', N'MJ-23016-2023年第一二批备份模-A类钣金', N'M230091', N'工程模', N'5', N'1', N'D+35', N'根据客户要求提供', N'客户', N'15.2000', N'19.1000', N'-3.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192795', N'5616', N'202302210042', N'H7C06637A', N'H7C06637A', N'H7C06637A', N'H7C06637A', N'MJ-23016-2023年第一二批备份模-A类钣金', N'M230092', N'工程模', N'6', N'1', N'D+35', N'根据客户要求提供', N'客户', N'9.0000', N'12.6000', N'-3.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192795', N'5617', N'202302210043', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'MJ-23016-2023年第一二批备份模-A类钣金', N'M230093', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'客户', N'4.8000', N'5.0000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'192795', N'5618', N'202302210044', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'MJ-23016-2023年第一二批备份模-A类钣金', N'M230094', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'客户', N'4.8000', N'5.0000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5619', N'202303010029', N'SGM358L', N'BRY47468_001', N'BRY47468_001', N'BRY47468_001', N'邮件招标', N'M230095', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, N'“0” 代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5620', N'202303010030', N'SGM358L', N'26208313_002
26208262_002', N'26208313_002
26208262_002', N'26208313_00226208262_002', N'邮件招标', N'M230096', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5621', N'202303010031', N'SGM358L', N'BRY58595_001
BRY58595_001', N'BRY58595_001
BRY58595_001', N'BRY58595_001BRY58595_001', N'邮件招标', N'M230097', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5622', N'202303010032', N'SGM358L', N'BRY58596_002.0001
BSH62353_001.0001', N'BRY58596_002.0001
BSH62353_001.0001', N'BRY58596_002.0001BSH62353_001.0001', N'邮件招标', N'M230098', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5623', N'202303010033', N'SGM358L', N'BRY64320_001
BRY65095_001', N'BRY64320_001
BRY65095_001', N'BRY64320_001BRY65095_001', N'邮件招标', N'M230099', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5624', N'202303010034', N'SGM358L', N'BRY88554_001
BRY89160_001', N'BRY88554_001
BRY89160_001', N'BRY88554_001BRY89160_001', N'邮件招标', N'M230100', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5625', N'202303010035', N'SGM358L', N'BRY64450_001
BRY65099_001', N'BRY64450_001
BRY65099_001', N'BRY64450_001BRY65099_001', N'邮件招标', N'M230101', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5626', N'202303010036', N'SGM358L', N'BRY64363_001
BRY65100_001', N'BRY64363_001
BRY65100_001', N'BRY64363_001BRY65100_001', N'邮件招标', N'M230102', N'工程模', N'5', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5627', N'202303010037', N'SGM358L', N'BSH21653_001
BSH21659_001', N'BSH21653_001
BSH21659_001', N'BSH21653_001BSH21659_001', N'邮件招标', N'M230103', N'工程模', N'4', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'193377', N'5628', N'202303010039', N'SGM358L', N'BRU56445_001
BRU56446_001', N'BRU56445_001
BRU56446_001', N'BRU56445_001BRU56446_001', N'邮件招标', N'M230104', N'工程模', N'6', N'1', N'2023/05/20', N'2套', N'客户', N'0.0000', NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194023', N'5629', N'202303140018', N'2321953', N'2321953', N'2321953', N'电气盒盖', N'邮件招标', N'M230105', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.2000', N'6.7000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194023', N'5630', N'202303140019', N'23219602322070', N'2321960
2322070', N'2321960
2322070', N'电器盒隔板', N'邮件招标', N'M230106', N'工程模', N'5', N'1', N'D+25', N'根据客户要求提供', N'客户', N'19.0000', N'20.2000', N'-1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194023', N'5631', N'202303140020', N'2322071', N'2322071', N'2322071', N'隔板', N'邮件招标', N'M230107', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.0000', N'4.5000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194023', N'5632', N'202303140021', N'2321964', N'2321964', N'2321964', N'连接板', N'邮件招标', N'M230108', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.0000', N'3.5000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194023', N'5633', N'202303140022', N'2321965', N'2321965', N'2321965', N'连接板', N'邮件招标', N'M230109', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.0000', N'7.5000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194252', N'5634', N'202303170017', N'W1P', N'2320163', N'2320163', N'电器盒', N'系统招标', N'M230110', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.7000', N'7.6000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194252', N'5635', N'202303170018', N'W1P', N'2320182', N'2320182', N'电器盒盖', N'系统招标', N'M230111', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.7000', N'6.5000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194891', N'5636', N'202303290060', N'W4A', N'2312799', N'IMJ6210020043D2302000005-001', N'左端板', N'W4A钣金模具开模招标申请', N'M230112', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'待定', N'7.0000', N'9.0000', N'-2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'194891', N'5637', N'202303290061', N'W4A', N'2312800', N'IMJ6210020043D2302000005-002', N'右端板', N'W4A钣金模具开模招标申请', N'M230113', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'待定', N'10.4000', N'11.8000', N'-1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'195768', N'5638', N'202304100075', N'1312632', N'1312632', N'内部壁挂', N'内部壁挂', N'邮件', N'M230114', N'工程模', N'2', N'1', N'2023/04/30', N'根据客户要求提供', N'客户', N'4.2000', N'4.1000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196067', N'5639', N'202304140037', N'32H1背板', N'C23003901-07', N'JHD315H1H91-TXL1B1', N'32H1背板', N'邮件', N'M230116', N'工程模', N'7', N'1', N'2023/05/09', N'根据客户要求提供', N'客户', N'56.0000', NULL, N'56.0000', NULL, N'T1必须符合海信要求，佣金3万负责售后。')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196088', N'5640', N'202304150016', N'86WZ81D', N'1312627
', N'金属支架\RSAG8.038.9659\黑\ROH', N'金属支架', N'协商接单', N'M230115', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'5.5000', N'4.8000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196298', N'5641', N'202304200029', N'左右压板', N'左右压板', N'左右压板', N'左右压板', N'左右压板', N'M230117', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'1.6000', N'2.0000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196442', N'5642', N'202304230005', N'W1P连接板', N'2329840', N'2329840', N'连接板', N'IMJ6210020028D2304000001-001', N'M230120', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.0000', N'3.2000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196520', N'5643', N'202304240054', N'VL5K', N'1313495', N'RSAG8.038.9682', N'接地弹片', N'邮件招标', N'M230118', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'3.3000', N'2.0000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196520', N'5644', N'202304240055', N'VL5K', N'1313486', N'RSAG8.038.9681', N'压紧弹片', N'邮件招标', N'M230119', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'3.7000', N'2.2000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196597', N'5645', N'202304250007', N'55R7K', N'1313342', N'金属支架\RSAG8.038.9676\中性\ROH
', N'金属支架', N'BID20230419001', N'M230128', N'工程模', N'9', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'35.0000', N'41.7000', N'-6.7000', N'27.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196597', N'5646', N'202304250008', N'55R7K', N'1313295', N'金属支架\RSAG8.038.9670\中性\ROH
', N'金属支架', N'BID20230419001', N'M230129', N'工程模', N'6', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'12.0000', N'11.8000', N'0.2000', N'6.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196597', N'5647', N'202304250009', N'55R7K', N'1313294', N'金属支架\RSAG8.038.9669\中性\ROH
', N'金属支架', N'BID20230419001', N'M230130', N'工程模', N'7', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'20.0000', N'22.0000', N'-2.0000', N'8.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196597', N'5648', N'202304250010', N'55R7K', N'1313296', N'金属支架\RSAG8.038.9671\中性\ROH
', N'金属支架', N'BID20230419001', N'M230131', N'工程模', N'6', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'12.0000', N'11.9000', N'0.1000', N'6.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196597', N'5649', N'202304250011', N'55R7K', N'1313293', N'金属支架\RSAG8.038.9668\中性\ROH
', N'金属支架', N'BID20230419001', N'M230132', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'6.5000', N'6.4000', N'0.1000', N'3.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196597', N'5650', N'202304250012', N'55R7K', N'1313292', N'金属支架\RSAG8.038.9667\中性\ROH
', N'金属支架', N'BID20230419001', N'M230133', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'6.5000', N'6.4000', N'0.1000', N'3.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196597', N'5651', N'202304250013', N'HT007', N'1313627', N'RSAG8.038.9684
', N'冲压钣金', N'BID20230419001', N'M230134', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.4000', N'3.1000', N'0.3000', N'1.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196908', N'5652', N'202305030023', N'电子设备PC2', N'2329510', N'毛坯件（下面板）-KJ20000762', N'毛坯件（下面板）', N'电子设备PC2钣金模具招标', N'M230121', N'工程模', N'3', N'1', N'2023/05/27', N'根据客户要求提供', N'待定', N'23.5000', N'24.5000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196908', N'5653', N'202305030024', N'电子设备PC2', N'2329512', N'上面板-KJT0410427', N'上面板', N'电子设备PC2钣金模具招标', N'M230122', N'工程模', N'4', N'1', N'2023/05/27', N'根据客户要求提供', N'待定', N'34.0000', N'36.0000', N'-2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196908', N'5654', N'202305030025', N'电子设备PC2', N'2329514', N'支撑板（底座中部）-KJT0002881', N'支撑板（底座中部）', N'电子设备PC2钣金模具招标', N'M230123', N'工程模', N'3', N'1', N'2023/05/27', N'根据客户要求提供', N'待定', N'2.0000', N'1.9000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196908', N'5655', N'202305030026', N'电子设备PC2', N'2329515', N'支撑板（侧板前）-KJT0002882', N'支撑板（侧板前）', N'电子设备PC2钣金模具招标', N'M230124', N'工程模', N'3', N'1', N'2023/05/27', N'根据客户要求提供', N'待定', N'4.0000', N'4.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196908', N'5656', N'202305030027', N'电子设备PC2', N'2329516', N'支撑板（侧板后）-KJT0002883', N'支撑板（侧板后）', N'电子设备PC2钣金模具招标', N'M230125', N'工程模', N'3', N'1', N'2023/05/27', N'根据客户要求提供', N'待定', N'11.0000', N'10.6000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196908', N'5657', N'202305030028', N'电子设备PC2', N'2329517', N'支撑板（管路支架）-KJT00002884', N'支撑板（管路支架）', N'电子设备PC2钣金模具招标', N'M230126', N'工程模', N'3', N'1', N'2023/05/27', N'根据客户要求提供', N'待定', N'3.0000', N'3.2000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'196908', N'5658', N'202305030029', N'电子设备PC2', N'2329528', N'电机支架-KJ13020038', N'电机支架', N'电子设备PC2钣金模具招标', N'M230127', N'工程模', N'4', N'1', N'2023/05/27', N'根据客户要求提供', N'待定', N'17.0000', N'17.8000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'198275', N'5659', N'202305090062', N'BCD-505', N'2288443
', N'B04011090-106', N'U壳（主控板盒冲切模）', N'邮件招标', N'M230135', N'工程模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.2800', N'4.5000', N'-0.2200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'198344', N'5660', N'202305100024', N'PECO Φ7.95  SENSOR SWAGING  DIES  ', N'PECO Φ7.95  SENSOR SWAGING  DIES  ', N'PECO Φ7.95  SENSOR SWAGING  DIES  ', N'PECO Φ7.95  SENSOR SWAGING  DIES  ', N'邮件', N'L230001', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.3200', NULL, N'0.3200', NULL, N'零件加工')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'198344', N'5661', N'202305100025', N'PTS Φ8  SENSOR SWAGING  DIES ', N'PTS Φ8  SENSOR SWAGING  DIES ', N'PTS Φ8  SENSOR SWAGING  DIES ', N'PTS Φ8  SENSOR SWAGING  DIES ', N'邮件', N'L230002', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.3200', NULL, N'0.3200', NULL, N'零件加工')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'198479', N'5662', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'198479', N'5663', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'198745', N'5664', N'202305170037', N'金属条传感器', N'EHG10008S', N'M31123E3910A', N'0030101330', N'邮件招标', N'M230136', N'连续模', N'1', N'1', N'D+40', N'根据客户要求提供', N'客户', N'3.0000', N'4.6000', N'-1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'198784', N'5665', N'202305180002', N'RNTS OPERATOR', N'RNTS OPERATOR', N'RNTS OPERATOR', N'RNTS OPERATOR', N'邮件招标', N'M230137', N'连续模', N'1', N'1', N'2023/06/30', N'根据客户要求提供', N'瑞利杰', N'2.8250', NULL, N'2.8250', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199022', N'5666', N'202305220025', N'B4M', N'2334998', N'2334998', N'左支撑件', N'系统招标', N'M230138', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'客户', N'4.2000', N'4.1000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199022', N'5667', N'202305220026', N'B4M', N'2335005', N'2335005', N'板换固定板', N'系统招标', N'M230139', N'工程模', N'3', N'1', N'D+35', N'根据客户要求提供', N'客户', N'6.3000', N'6.3000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199022', N'5668', N'202305220027', N'B4M', N'2335008', N'2335008', N'右支撑件', N'系统招标', N'M230140', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'客户', N'7.7000', N'7.1000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199022', N'5669', N'202305220028', N'B4M', N'2335025', N'2335025', N'导流板', N'系统招标', N'M230141', N'连续模', N'1', N'1', N'D+35', N'根据客户要求提供', N'客户', N'6.0000', N'5.9000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199097', N'5670', N'202305230028', N'BCD-260W日本项目模具招标13组', N'2333938
', N'B04041423 ', N'底钢加强铁右', N'系统招标', N'M230142', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.1000', N'5.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199097', N'5671', N'202305230029', N'BCD-260W日本项目模具招标13组', N'2333938
', N'B04041423 ', N'底钢加强铁左', N'系统招标', N'M230143', N'工程模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'1.7000', N'1.7000', N'0.0000', NULL, N'P2 P3 左右件共模（更换折弯块 外定位 区分）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199097', N'5672', N'202305230020', N'BCD-260W日本项目模具招标13组', N'2334013
', N'B04051436 ', N'门加强铁', N'系统招标', N'M230144', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.9800', N'5.9800', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199097', N'5673', N'202305230021', N'BCD-260W日本项目模具招标13组', N'2333797
', N'B04081351 ', N'中前梁加强铁', N'系统招标', N'M230145', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.9000', N'4.9000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199370', N'5674', N'202305290005', N'BD-366', N'2330407', N'L04051922  ', N'底部加强铁', N'BD-366新开模招标5组', N'M230146', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'8.8000', N'9.3000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199370', N'5675', N'202305290006', N'BD-366', N'2335446
2335448', N'L04112358/L04112357(左）', N'三角加强铁', N'BD-366新开模招标5组', N'M230147', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.0000', N'6.5000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199370', N'5676', N'202305290007', N'BD-366', N'2330466', N'L04040500 ', N'箱底板', N'BD-366新开模招标5组', N'M230148', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'18.1000', N'20.0000', N'-1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199370', N'5677', N'202305290008', N'BD-366', N'2330420', N'L04090610 ', N'压缩机支撑板', N'BD-366新开模招标5组', N'M230149', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'12.8000', N'15.3000', N'-2.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'199831', N'5678', N'202306050011', N'H7D03764A', N'H7D03764A', N'H7D03764A', N'吊钩', N'邮件招标', N'M230150', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'6.0000', N'5.3000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200063', N'5679', N'202306080023', N' TS Φ5  SENSOR SWAGING  DIES ', N' TS Φ5  SENSOR SWAGING  DIES ', N' TS Φ5  SENSOR SWAGING  DIES ', N' TS Φ5  SENSOR SWAGING  DIES ', N'邮件招标', N'L230003', N'连续模', N'1', N'2', N'D+7', N'根据客户要求提供', N'客户', N'0.4000', NULL, N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200063', N'5680', N'202306080024', N' TS Φ5.8  SENSOR SWAGING  DIES', N' TS Φ5.8  SENSOR SWAGING  DIES', N' TS Φ5.8  SENSOR SWAGING  DIES', N' TS Φ5.8  SENSOR SWAGING  DIES', N'邮件招标', N'L230004', N'连续模', N'1', N'2', N'D+7', N'根据客户要求提供', N'客户', N'0.2000', NULL, N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200352', N'5681', N'202306140037', N'SC-728', N'2337981 ', N'L04112380', N' 固定板 ', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230151', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.0000', N'1.8000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200352', N'5682', N'202306140038', N'SC-728', N'2340014 ', N'L04202083', N'风扇电机支架', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230152', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.8000', N'5.0000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200352', N'5683', N'202306140039', N'SC-728', N' 2297805 ', N'L01080323', N'下铰链 ', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230153', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.5000', N'4.0000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200352', N'5684', N'202306140040', N'SC-728', N' 2293975 ', N'L01080348', N' 上铰链 ', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230154', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.0000', N'3.6000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200669', N'5685', N'202306210001', N'436', N'2340611', N'L01400173

IMJ6370020020D2306000001-002', N'锁片', N'关于436新开锁片模具招标', N'M230155', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.7000', N'6.5000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200714', N'5686', N'202306210030', N'2338303', N'2338303', N'X04010525', N'顶盖加强件', N'罗马假日招标5组', N'M230156', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.5000', N'6.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200714', N'5687', N'202306210031', N'2338346', N'2338346', N'X04010526', N'加强件 钣金前板', N'罗马假日招标5组', N'M230157', N'工程模', N'5', N'1', N'D+25', N'根据客户要求提供', N'客户', N'57.0000', N'55.0000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'200714', N'5688', N'202306210032', N'2338349', N'2338349', N'X04010527', N'加强件 钣金铰链加强件', N'罗马假日招标5组', N'M230158', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.5000', N'2.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201268', N'5689', N'202307030018', N'可口可乐SC-728', N'2293975', N'L01080348', N'上铰链', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230159', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.0000', N'3.4000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201268', N'5690', N'202307030019', N'可口可乐SC-728', N'2297805', N'L01080323', N'下铰链', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230160', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.5000', N'4.0000', N'0.5000', NULL, N'P2 P3 共机（1模2穴）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201268', N'5691', N'202307030020', N'可口可乐SC-728', N'2340014', N'L04202083', N'风扇电机支架', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230161', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.8000', N'6.3000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201268', N'5692', N'202307030021', N'可口可乐SC-728', N'2337981', N'L04112380', N'固定板', N'关于可口可乐SC-728型号新开钣金模具招标', N'M230162', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.0000', N'1.8000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201515', N'5693', N'202307060008', N'SC-620 立柜  7组', N'2336231', N'IMJ6370010015D2305000010-006', N'加强铁', N'关于立柜SC-620转产模具-7组招标', N'M230159', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.8000', N'6.8000', N'-2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201515', N'5694', N'202307060009', N'SC-620 立柜  7组', N'2337550', N'IMJ6370010015D2305000010-022', N'后背板', N'关于立柜SC-620转产模具-7组招标', N'M230160', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.0000', N'3.7000', N'-0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201583', N'5695', N'202307070032', N'芬兰卧柜&风冷228W项目', N'2340162
2340163
2340164', N'L04070081', N'拉手加强铁', N'关于芬兰卧柜&风冷228W项目新开模具招标-15组', N'M230161', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.5000', N'8.7000', N'-2.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201583', N'5696', N'202307070033', N'芬兰卧柜&风冷228W项目', N'2340911', N'L04051942', N'底部加强铁左', N'关于芬兰卧柜&风冷228W项目新开模具招标-15组', N'M230162', N'工程模', N'5', N'1', N'D+25', N'根据客户要求提供', N'客户', N'11.0000', N'14.9000', N'-3.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201583', N'5697', N'202307070035', N'SC-728项目第五批模具招标-5组', N'2293954', N'L04040477', N'箱底板', N'关于SC-728项目第五批模具招标-5组钣金关于SC-728项目第五批模具招标-5组钣金', N'M230163', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'18.0000', N'18.1000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201583', N'5698', N'202307070036', N'SC-728项目第五批模具招标-5组', N'2334774', N'L04040502', N'箱顶板', N'关于SC-728项目第五批模具招标-5组钣金', N'M230164', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'11.0000', N'13.4000', N'-2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201583', N'5699', N'202307070037', N'SC-728项目第五批模具招标-5组', N'2293957', N'L04112180', N'安装板', N'关于SC-728项目第五批模具招标-5组钣金', N'M230165', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.3000', N'4.3000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201786', N'5700', N'202307110045', N'智炫 9组', N'2341602
2341603', N'ZB2230703027
ZB2230703028', N'加强件左上 /右上', N'智炫系列DD平台9组', N'M230166', N'连续模', N'1', N'1', N'D+40', N'根据客户要求提供', N'客户', N'15.1000', N'15.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201786', N'5701', N'202307110046', N'智炫 9组', N'2341604
2341605', N'ZB2230703029
ZB2230703030', N'加强件左下/右下', N'智炫系列DD平台9组', N'M230167', N'连续模', N'1', N'1', N'D+40', N'根据客户要求提供', N'客户', N'23.0000', N'23.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201786', N'5702', N'202307110047', N'智炫 9组', N'2341709 ', N'ZB2230703043', N'铰链加强板', N'智炫系列DD平台9组', N'M230168', N'连续模', N'1', N'1', N'D+40', N'根据客户要求提供', N'客户', N'7.6000', N'7.2000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201867', N'5703', N'202307130007', N'智炫 7组', N'23241587 ', N'前板', N'前板', N'智炫系列DD平台7组', N'M230169', N'工程模', N'6', N'1', N'D+40', N'根据客户要求提供', N'客户', N'75.5000', N'76.8000', N'-1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201867', N'5704', N'202307130008', N'智炫 7组', N'2341598', N'排水泵门盖', N'排水泵门盖', N'智炫系列DD平台7组', N'M230170', N'工程模', N'2', N'1', N'D+40', N'根据客户要求提供', N'客户', N'2.0000', N'2.9000', N'-0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201867', N'5705', N'202307130009', N'智炫 7组', N'2341434  ', N'前板铰链加强件', N'前板铰链加强件', N'智炫系列DD平台7组', N'M230171', N'连续模', N'1', N'1', N'D+40', N'根据客户要求提供', N'客户', N'4.2000', N'4.5000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'201867', N'5706', N'202307130010', N'智炫 7组', N'2341600 ', N'排水泵门盖组件', N'排水泵门盖组件', N'智炫系列DD平台7组', N'M230172', N'连续模', N'1', N'1', N'D+40', N'根据客户要求提供', N'客户', N'0.9000', N'0.9000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'203507', N'5707', N'202307270006', N'7S热泵干衣机连接板', N'2342027
2342028', N'连接板', N'7S热泵干衣机连接板', N'7S热泵干衣机连接板', N'M230173', N'工程模', N'4', N'1', N'D+30', N'根据客户要求提供', N'客户', N'9.0000', N'7.6000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'203573', N'5708', N'202307280025', N' BCD-265W', N'2338655', N'导轨L型固定板', N'导轨L型固定板', N'关于日本全新两门新品项目新开导轨固定板招标', N'M230174', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'待定', N'2.4000', N'2.5000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'203739', N'5709', N'202308010009', N'智炫 DD', N'2348905', N'平台蒸汽发生器连接件', N':IMJ6370020008D2307000022-010', N'智炫系列DD平台蒸汽发生器连接件', N'M230175', N'工程模', N'3', N'1', N'D+30', N'根据客户要求提供', N'客户', N'8.5000', N'6.6000', N'1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'203769', N'5710', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'203827', N'5711', N'202308020007', N'北斗项目', N'2021695', N'2021695', N'前上加强件', N'自制', N'M230176', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'0.0000', NULL, N'0.0000', NULL, N'下料尺寸汇报李总之后再开模具"0 " 代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'204190', N'5712', N'202308080003', N'干衣机', N'2346876', N'IMJ6370020008D2307000007-001', N'干衣机连接板 ', N'干衣机连接板', N'M230177', N'工程模', N'2', N'1', N'D+23', N'根据客户要求提供', N'客户', N'5.3000', N'3.5000', N'1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'204786', N'5713', N'202308210027', N'M31123E4792A', N'00330301007
0030100370
0030102116', N'DES01013451 DES01013473 DES01013482', N'控制杆', N'2023081266919', N'M230178', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.6000', N'4.0000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'204992', N'5714', N'202308240014', N'U型支架', N'2351839 ', N'U型支架', N'U型支架', N'智炫系列香薰新风模块-U型支架新开模招标', N'M230179', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'待定', N'4.6000', N'3.9000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205177', N'5715', N'202308280013', N'加热管支架', N'11063356', N'
11063356 海尔洗涤 2023081266920', N'加热管支架', N'系统招标', N'M230188', N'连续模', N'1', N'1', N'2023/09/27', N'根据客户要求提供', N'客户', N'5.2000', N'3.9000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5716', N'202308300019', N'C1K变频窗机&W4A项目', N'2350424', N'C23015001-04', N'外壳', N'邮件招标', N'M230180', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'44.0000', N'44.4000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5717', N'202308300020', N'C1K变频窗机&W4A项目', N'2331328', N'C23014601-04', N'右侧板上', N'邮件招标', N'M230181', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'24.0000', N'30.0000', N'-6.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5718', N'202308300021', N'C1K变频窗机&W4A项目', N'2331335', N'C23014701-04', N'维修板上', N'邮件招标', N'M230182', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'20.0000', N'23.3000', N'-3.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5719', N'202308300022', N'C1K变频窗机&W4A项目', N'2350424', N'C23014901-04', N'底座', N'邮件招标', N'M230183', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'26.0000', N'39.9000', N'-13.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5720', N'202308300023', N'C1K变频窗机&W4A项目', N'2350430', N'C23015101', N'连接板', N'邮件招标', N'M230184', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'8.5000', N'15.9000', N'-7.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5721', N'202308300024', N'C1K变频窗机&W4A项目', N'2350431', N'C23015201', N'连接板', N'邮件招标', N'M230185', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.5000', N'10.5000', N'-3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5722', N'202308300025', N'C1K变频窗机&W4A项目', N'2350433', N'C23015301-04', N'隔板', N'邮件招标', N'M230186', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'13.0000', N'16.4000', N'-3.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205312', N'5723', N'202308300026', N'C1K变频窗机&W4A项目', N'2350438', N'C23015401-04', N'顶板', N'邮件招标', N'M230187', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'19.0000', N'24.3000', N'-5.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205561', N'5724', N'202309020018', N'w系列', N'上壳', N'w系列壁挂前面板模具', N'上壳', N'邮件招标', N'M230189', N'连续模', N'1', N'1', N'D+28', N'根据客户要求提供', N'瑞利杰', N'10.6600', N'10.6600', N'0.0000', N'2.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205561', N'5725', N'202309020019', N'w系列', N'后壳', N'W系列壁挂后面板模具', N'后壳', N'邮件招标', N'M230190', N'连续模', N'1', N'1', N'D+28', N'根据客户要求提供', N'瑞利杰', N'15.5000', N'15.5000', N'0.0000', N'1.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205627', N'5726', N'202309040014', N'前板', N'2352393 ', N'前板', N'前板', N'洗衣机大直径平台120mm控板+BLDC平台', N'M230191', N'工程模', N'5', N'1', N'2023/10/15', N'根据客户要求提供', N'客户', N'70.0000', N'76.8000', N'-6.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205627', N'5727', N'202309040015', N'后盖板', N'2334289 ', N'后盖板', N'后盖板', N'洗衣机大直径平台120mm控板+BLDC平台', N'M230192', N'工程模', N'2', N'1', N'2023/10/15', N'根据客户要求提供', N'客户', N'8.0000', N'10.8000', N'-2.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205800', N'5728', NULL, N'加工费', N'日期2023年3月27如', N'2023年03月27日', N'加工费', N'邮件招标', N'系统生成', NULL, NULL, NULL, N'2023/03/27', NULL, NULL, N'1.7972', N'0.0000', N'1.7972', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205948', N'5729', N'202309110034', N'SC-728', N'2293968', N'2293968', N'箱框部件', N'SC-728可口可乐模具招标方案（第七批）- -9组', N'M230193', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'8.9000', N'9.2000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205948', N'5730', N'202309110035', N'SC-728', N'2341326', N'2341326', N'导风竖板', N'SC-728可口可乐模具招标方案（第七批）- -9组', N'M230194', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.3000', N'2.3000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205948', N'5731', N'202309110036', N'SC-728', N'2342593', N'2342593', N'机舱护罩', N'SC-728可口可乐模具招标方案（第七批）- -9组', N'M230195', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.4000', N'7.4000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205948', N'5732', N'202309110037', N'SC-728', N'2293967', N'2293967', N'底部安装板', N'SC-728可口可乐模具招标方案（第七批）- -9组', N'M230196', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'9.9000', N'10.2000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205994', N'5733', N'202309120008', N'干衣机', N'2352946', N'IMJ6370020008D2308000008-012', N'内筒前盖', N'超薄干衣机钣金模具招标-7组（侧板）', N'M230197', N'工程模', N'4', N'1', N'2023/10/20', N'根据客户要求提供', N'客户', N'38.0000', N'38.9000', N'-0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'205994', N'5734', N'202309120009', N'干衣机', N'2352947', N'IMJ6370020008D2308000008-013', N'侧板', N'超薄干衣机钣金模具招标-7组（侧板）', N'M230198', N'工程模', N'4', N'1', N'2023/10/20', N'根据客户要求提供', N'客户', N'30.0000', N'32.9000', N'-2.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206361', N'5735', N'202309200005', N'HZ65E3D', N'1209657', N'金属支架\RSAG8.038.7112\中性\ROH', N'金属支架', N'邮件', N'M230199', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.0500', NULL, N'4.0500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206361', N'5736', N'202309200006', N'HZ65E3D', N'1212664', N'金属支架\RSAG8.038.7191\中性\ROH', N'金属支架', N'邮件', N'M230200', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.0500', NULL, N'4.0500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206502', N'5737', N'202309220040', N'底座脚', N'2289328', N'IMJ6210030057D2308000013-031', N'底座脚', N'备份钣金模具B招标', N'M230201', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.5000', N'8.5000', N'-3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206502', N'5738', N'202309220041', N'连接板', N'1465591', N'IMJ6210030057D2308000013-035', N'连接板', N'备份钣金模具B招标', N'M230202', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.3700', N'5.3000', N'-0.9300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206542', N'5739', N'202309230012', N'SC-700', N'2355087', N'IMJ6370020034D2308000002-001', N'风机支架', N'关于SC-700风机支架新开模招标', N'M230203', N'连续模', N'5', N'1', N'D+25', N'根据客户要求提供', N'客户', N'8.0000', N'7.6000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206542', N'5740', N'202309230020', N'SC-428', N'2248629', N'IMJ6370010015D2308000005-001', N'温控器支架', N'关于SC-428温控器支架新开模招标', N'M230204', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.9000', N'2.9000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206543', N'5741', N'202309230017', N'330左右侧板加强铁', N'1631011
1631010', N'IMJ6370020023D2309000023-001', N'秦岭箱底部件加强铁', N'新开330左右侧板加强铁模具', N'M230205', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.6000', N'4.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206563', N'5742', N'202309230035', N'钣金件', N'BME23-CT101-108', N'C1100/2.0', N'BME23-CT101', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'2023/09/26', N'10', N'客户', N'1.2000', N'1.2435', N'-0.0435', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'206902', N'5743', N'202309280025', N'U形壳体', N'0120103382', N'PZF560HGWBB', N'U形壳体', N'系统', N'M230206', N'工程模', N'4', N'1', N'D+45', N'根据客户要求提供', N'客户', N'70.0000', N'46.8000', N'23.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208357', N'5744', NULL, N'SC-728', N'2244253', N'L04060217', N'下前梁', N'关于SC-728WLHP下前梁加强铁改模免招标', N'系统生成', N'工程模', NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208357', N'5745', NULL, N'SC-728', N'2244255', N'L04051701', N'下前梁加强铁', N'关于SC-728WLHP下前梁加强铁改模免招标', N'系统生成', N'工程模', NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208357', N'5746', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208365', N'5747', N'202310090016', N'喷淋器上壳（下喷顶部）', N'0120103558', N' CWY18-B369XQU1', N'喷淋器上壳（下喷顶部）', N'系统招标', N'M230207', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.0000', N'6.8000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208530', N'5748', N'202310130012', N'145衬板', N'1140580', N'L04110009', N'铰链衬板', N'关于145衬板备模招标', N'M230208', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'1.5000', N'1.2000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208531', N'5749', N'202310130021', N'BCD-518', N'2357068', N'B04091404', N'压缩机后罩', N'关于BCD-518（新）模具招标(第三批）18组-钣金', N'M230209', N'工程模', N'5', N'1', N'D+25', N'根据客户要求提供', N'客户', N'20.6200', N'22.2000', N'-1.5800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208531', N'5750', N'202310130022', N'BCD-518', N'2357072', N'B04131343', N'接水槽', N'关于BCD-518（新）模具招标(第三批）18组-钣金', N'M230210', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.5500', N'7.5000', N'-0.9500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208531', N'5751', N'202310130023', N'BCD-518', N'2357071', N'B04091405', N'压缩机托板', N'关于BCD-518（新）模具招标(第三批）18组-钣金', N'M230211', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'35.6000', N'39.0000', N'-3.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208631', N'5752', N'202310130025', N'立柜700', N'2245902', N'内胆顶板', N'L04021145', N'关于立柜700内胆顶板改模招标', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'1.9000', N'1.3504', N'0.5496', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'208843', N'5753', N'202310200038', N'BCD-260', N'2363160', N'B04061444', N'加强衬板', N'关于日本260全新两门新品项目衬板新开模招标', N'M230212', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.3000', N'2.1000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209223', N'5754', N'202310280024', N'2334774', N'2334774 附件 ', N'2334774 附件 ', N'箱顶板', N'自制', N'M230213', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'0.1500', N'-0.1500', NULL, N'自制 免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5755', N'202311020010', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'邮件', N'L230005', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1120', N'0.0480', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5756', N'202311020011', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'邮件', N'L230006', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1120', N'0.0480', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5757', N'202311020014', N'TS  Φ5 SUS SENSOR _ 2 DIES _ 毛细管', N'TS  Φ5 SUS SENSOR _ 2 DIES _ 毛细管', N'TS  Φ5 SUS SENSOR _ 2 DIES _ 毛细管', N'TS  Φ5 SUS SENSOR _ 2 DIES _ 毛细管', N'邮件', N'L230007', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.2000', N'0.1400', N'0.0600', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5758', N'202311020015', N'TS  Φ5  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ5  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ5  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ5  SUS SENSOR _ 2 DIES _ 注入口', N'邮件', N'L230008', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.2000', N'0.1400', N'0.0600', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5759', N'202311020012', N'TS  Φ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'TS  Φ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'TS  Φ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'TS  Φ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'邮件', N'L230009', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.2000', N'0.1400', N'0.0600', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5760', N'202311020013', N'TS  Φ5.8  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ5.8  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ5.8  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ5.8  SUS SENSOR _ 2 DIES _ 注入口', N'邮件', N'L230010', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.2000', N'0.1400', N'0.0600', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5761', N'202311020016', N'TS  Φ3  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ3  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ3  SUS SENSOR _ 2 DIES _ 注入口', N'TS  Φ3  SUS SENSOR _ 2 DIES _ 注入口', N'邮件', N'L230011', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1000', N'0.0700', N'0.0300', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5762', N'202311020019', N'PECO  Φ4.8 SUS SENSOR _ 4 DIES _ 注入口_16型', N'PECO  Φ4.8 SUS SENSOR _ 4 DIES _ 注入口_16型', N'PECO  Φ4.8 SUS SENSOR _ 4 DIES _ 注入口_16型', N'PECO  Φ4.8 SUS SENSOR _ 4 DIES _ 注入口_16型', N'邮件', N'L230012', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1500', N'0.1050', N'0.0450', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5763', N'202311020017', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO  Φ6.4 SUS SENSOR _ 4 DIES _ 注入口_25型', N'邮件', N'L230013', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1120', N'0.0480', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5764', N'202311020018', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'邮件', N'L230014', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1120', N'0.0480', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5765', N'202311020022', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'邮件', N'L230015', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1120', N'0.0480', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5766', N'202311020020', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ9.5 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'邮件', N'L230016', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1120', N'0.0480', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209498', N'5767', N'202311020021', N'PECO  Φ9.5 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO  Φ9.5 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO  Φ9.5 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO  Φ9.5 SUS SENSOR _ 4 DIES _ 注入口_25型', N'邮件', N'L230017', N'连续模', N'1', N'1', N'D+7', N'根据客户要求提供', N'客户', N'0.1600', N'0.1120', N'0.0480', NULL, N'补提案')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209503', N'5768', N'202311020001', N'2T1M2-00001', N'2T1M2-00001', N'2T1M2-00001', N'
2T1M2-00001
', N'邮件', N'系统生成', N'连续模', N'1', N'1', N'2023/11/25', N'15', N'客户', N'0.0000', N'0.0000', N'0.0000', N'32.8900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209503', N'5769', N'202311020002', N'2T1M2-00002', N'2T1M2-00002', N'2T1M2-00002', N'2T1M2-00002', N'邮件', N'系统生成', N'连续模', N'1', N'1', N'2023/11/25', N'15', N'客户', N'0.0000', N'0.0000', N'0.0000', N'6.1100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209524', N'5770', N'202311020057', N'超薄干衣机（3S）', N'2358893', N'IMJ6370020008D2310000001-005', N'法兰盘 ', N'超薄干衣机（3S）模具招标', N'M230214', N'工程模', N'3', N'1', N'2023/11/30', N'根据客户要求提供', N'客户', N'3.8000', N'2.6000', N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209527', N'5771', N'202311020060', N'50Z670N', N'12306845', N'RSAG8.038.50957', N'底座连接支架', N'XBJ20231030017', N'M230215', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'11.0000', N'10.5000', N'0.5000', N'7.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209527', N'5772', N'202311020061', N'43Z670N', N'1400651', N'RSAG8.038.51000', N'底座连接支架', N'XBJ20231030017', N'M230216', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'9.0000', N'8.7000', N'0.3000', N'6.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209565', N'5773', N'202311030020', N'55A51HEVS', N'1303727', N'RSAG8.038.9291-02', N'金属支架', N'邮件 复制模具', N'M230217', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'9.9000', NULL, N'9.9000', NULL, N'复制模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209565', N'5774', N'202311030019', N'55E3A', N'1214995', N'金属支架\RSAG8.038.7278\中性\ROH', N'金属支架', N'邮件复制模具', N'M230218', N'连续模', N'1', N'1', N'D+0', N'根据客户要求提供', N'瑞利杰', N'2.7000', NULL, N'2.7000', NULL, N'复制模具不开模具只收费用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209606', N'5775', N'202311040020', N'投币机系列', N'2352051', N'IMJ6370020008D2310000005-001', N'加强件X04010553', N'投币机前板加强件新开模招标', N'M230219', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.5000', N'5.6000', N'1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209691', N'5776', N'202311060019', N'前板', N'0180100806', N'DES01022808/A.001', N'前板', N'系统招标', N'M230220', N'工程模', N'5', N'1', N'D+50', N'根据客户要求提供', N'客户', N'65.0000', N'78.2000', N'-13.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209815', N'5777', N'202311080003', N'前板', N'0020104692', N'G100568BD12S', N'前板', N'系统招标', N'M230221', N'工程模', N'5', N'1', N'D+50', N'根据客户要求提供', N'客户', N'68.0000', N'78.2000', N'-10.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209858', N'5778', N'202311090030', N'BCD-518', N'2356949
2362551', N'B09023479-001/B09023479-002', N'门限位块冲切成型', N'关于BCD-518（新）模具招标方案(第四批）24组-钣金招标', N'M230222', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.2000', N'4.9000', N'-2.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209858', N'5779', N'202311090031', N'BCD-518', N'2363937', N'B04051455', N'端盖加强铁', N'关于BCD-518（新）模具招标方案(第四批）24组-钣金招标', N'M230223', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.8000', N'1.8000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209858', N'5780', N'202311090032', N'BCD-518', N'2362542
2362544', N'B04191617-001/B04191617-002', N'门限位块', N'关于BCD-518（新）模具招标方案(第四批）24组-钣金招标', N'M230224', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.0000', N'2.3000', N'3.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'209941', N'5781', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'210189', N'5782', N'202311160019', N'NGFL28', N'0020101686', N'DES01013516/A.001
2023081266920
', N'内筒前法兰', N'系统招标', N'M230227', N'工程模', N'5', N'1', N'D+45', N'根据客户要求提供', N'客户', N'39.0000', N'50.5000', N'-11.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'210197', N'5783', N'202311160029', N'BCD-518', N'2365744', N'B04011832', N'U壳（冲电控盒孔）', N'关于BCD-518（新）模具招标方案(第五批）27组-钣金招标', N'M230225', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.0000', N'3.5000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'210286', N'5784', N'202311180019', N'2255981', N'2255981', N'L04021203
IMJ6370020020D2311000003-001', N'内胆围板', N'关于内胆围板开孔加大模具改模招标', N'系统生成', N'连续模', N'1', N'1', N'D+10', N'根据客户要求提供', N'客户', N'1.2000', N'0.4803', N'0.7197', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'210288', N'5785', N'202311180022', N'导流板', N'2370560', N'IMJ6210020043D2311000004-001', N'导流板落冲模', N'平度工厂开导流板钣金模招标', N'M230226', N'连续模', N'1', N'1', N'2023/12/10', N'根据客户要求提供', N'客户', N'6.0000', N'4.5000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'210470', N'5786', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'210791', N'5787', N'202311290001', N'SC-800', N'2224570  ', N'L04051675', N'底部加强铁左', N'关于SC-800钣金件模具改模招标', N'系统生成', N'连续模', N'1', N'1', N'D+10', N'根据客户要求提供', N'客户', N'1.6000', N'1.2543', N'0.3457', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211057', N'5788', N'202312020012', N'1210119', N'1210119', N'H7B12163A
C230189 ', N'顶护网中支撑板', N'邮件招标', N'M230230', N'工程模', N'7', N'1', N'2024/01/5', N'根据客户要求提供', N'客户', N'0.0000', N'24.3000', N'-24.3000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211057', N'5789', N'202312020013', N'1210126', N'1210126', N'H7B12164A
C230190', N'上面板中支撑板A', N'邮件招标', N'M230231', N'工程模', N'5', N'1', N'2024/01/5', N'根据客户要求提供', N'客户', N'0.0000', N'12.4000', N'-12.4000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211057', N'5790', N'202312020014', N'1212308', N'1212308', N'H7B12164B 
C23019', N'A上面板中支撑板B', N'邮件招标', N'M230232', N'工程模', N'3', N'1', N'2024/01/5', N'根据客户要求提供', N'客户', N'0.0000', N'8.3000', N'-8.3000', NULL, N'P4 P5 两序与1210126共模生产')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211070', N'5791', N'202312020034', N'L2C', N'1462331', N'1462331', N'密封板', N'平度工厂L2C钣金备份模具招标', N'M230228', N'工程模', N'3', N'1', N'D+50', N'根据客户要求提供', N'客户', N'11.5000', N'14.1000', N'-2.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211070', N'5792', N'202312020035', N'L2C', N'1462301
1462304', N'1462301
1462304', N'侧板', N'平度工厂L2C钣金备份模具招标', N'M230229', N'工程模', N'3', N'1', N'D+50', N'要求提供', N'客户', N'31.5000', N'37.0000', N'-5.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211404', N'5793', N'202312090021', N'0180100813', N'0180100813', N'2023110768081', N'通风口装饰件', N'系统招标', N'M230233', N'工程模', N'4', N'1', N'D+45', N'根据客户要求提供', N'客户', N'6.0000', N'6.5000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211496', N'5794', NULL, NULL, NULL, NULL, N'加强件右下', N'54L&58L&60L&66L&76L右下加强件改模招', N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211496', N'5795', NULL, NULL, NULL, NULL, N'侧下左/右加强件', N'54L&58L&60L&66L&76L右下加强件改模招', N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211496', N'5796', NULL, NULL, NULL, NULL, N'右下加强件', N'54L&58L&60L&66L&76L右下加强件改模招', N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211496', N'5797', NULL, NULL, NULL, NULL, N'侧下左/右加强件', N'54L&58L&60L&66L&76L右下加强件改模招', N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211496', N'5798', NULL, NULL, NULL, NULL, N'侧下左/右加强件', N'54L&58L&60L&66L&76L右下加强件改模招', N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211533', N'5799', N'202312120033', N'昆仑项目', N'2366219', N'B05292182', N'门左边框', N'关于昆仑项目边框及加强铁钣金模具招标', N'M230234', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'29.0000', N'30.8000', N'-1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211533', N'5800', N'202312120034', N'昆仑项目', N'2366221', N'B05292185', N'门右边框', N'关于昆仑项目边框及加强铁钣金模具招标', N'M230235', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'19.0000', N'20.2000', N'-1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211533', N'5801', N'202312120035', N'昆仑项目', N'2366239', N'B04051457', N'门右边框加强铁', N'关于昆仑项目边框及加强铁钣金模具招标', N'M230236', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.6000', N'7.0000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'211533', N'5802', N'202312120036', N'昆仑项目', N'2366227', N'B04051456', N'门左边框加强铁', N'关于昆仑项目边框及加强铁钣金模具招标', N'M230237', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'14.0000', N'15.4000', N'-1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'212617', N'6799', N'202312130118', N'致炫I5', N'2373348', N'IMJ6370020008D2311000015-001', N'前板', N'超薄干衣机致炫I5外观前板新开模招标', N'M230238', N'工程模', N'6', N'1', N'D+40', N'根据客户要求提供', N'客户', N'87.5000', N'79.1000', N'8.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'212617', N'6800', N'202312130119', N'致炫I5', N'2373037', N'IMJ6370020008D2311000015-002', N'防尘罩', N'超薄干衣机致炫I5外观前板新开模招标', N'M230239', N'连续模', N'1', N'1', N'D+40', N'根据客户要求提供', N'客户', N'10.0000', N'9.4000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'212632', N'6801', N'202312140005', N'65寸背板', N'C23022801-07', N'bc_blu_65870', N'背板', N'邮件招标', N'M230240', N'工程模', N'7', N'1', N'2024/1/24', N'0', N'客户', N'155.5000', N'178.6000', N'-23.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'212695', N'6802', N'202312150020', N'VL7N新品招标', N'1320959', N'金属支架\RSAG8.038.8214\中性\ROH\X1
', N'金属支架', N'BID20231204003', N'M230241', N'工程模', N'5', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'18.0000', N'8.7000', N'9.3000', N'8.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'212695', N'6803', N'202312150025', N'VL7N新品招标', N'1320834', N'金属支架\RSAG8.038.9874\中
性\ROH', N'金属支架', N'BID20231204003', N'M230242', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'6.0000', N'3.0000', N'3.0000', N'4.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'212695', N'6804', N'202312150019', N'VL7N新品招标', N'1320517
1320661', N'金属支架\RSAG8.038.9828\中
性\ROH
金属支架\RSAG8.038.9843\中
', N'金属支架', N'BID20231204003', N'M230243', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'6.5000', N'2.7000', N'3.8000', N'7.6000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'213731', N'7802', N'202312160009', N'100L7N', N'1320497', N'支架\RSAG8.038.9824', N'支架', N'邮件招标100L7N 4款 冲压模具', N'M230244', N'工程模', N'6', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'10.2000', N'14.4000', N'-4.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'213731', N'7803', N'202312160010', N'100L7N', N'1320498', N'支架\RSAG8.038.9825', N'支架', N'邮件招标100L7N 4款 冲压模具', N'M230245', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'3.9000', N'5.6000', N'-1.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'213731', N'7804', N'202312160011', N'100L7N', N'1320499', N'支架\RSAG8.038.9826', N'支架', N'邮件招标100L7N 4款 冲压模具', N'M230246', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'3.5000', N'4.9000', N'-1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'213731', N'7805', N'202312160012', N'100L7N', N'1320500', N'支架\RSAG8.038.9827', N'支架', N'邮件招标100L7N 4款 冲压模具', N'M230247', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'2.4000', N'3.4000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214925', N'8802', N'202312210024', N'2331063B ', N'2331063B ', N'2331063B', N'阀板', N'邮件招标', N'M230248', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.8000', N'4.8000', N'0.0000', N'27.0359', N'模具费分摊分摊数量1500件，冲压件单价未税金额，不含模具分摊费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214925', N'8803', N'202312210025', N'B2304009', N'B2304009', N'B2304009', N'右侧板', N'邮件招标', N'M230249', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'11.9000', N'11.9000', N'0.0000', N'69.5545', N'模具费分摊分摊数量1500件冲压件单价未税金额不含模具分摊费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8804', N'202312210060', N'GAMORA', N'5B222-40174', N'BRACKET-PICKUP ', N'5B222-40174', N'邮件招标', N'M230250', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.6000', N'0.4648', N'0.1352', NULL, N'业务费待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8805', N'202312210061', N'GAMORA', N'5B222-40176', N'BRACKET-FEED', N'5B222-40176', N'邮件招标', N'M230251', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.4967', N'0.2958', N'0.2009', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8806', N'202312210048', N'GAMORA', N'5B227-40046', N'FRAME FUSER-REAR', N'5B227-40046', N'邮件招标', N'M230252', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'1.1396', N'0.7183', N'0.4213', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8807', N'202312210049', N'GAMORA', N'5B227-40040', N'BRACKET-LEVER PRESSURE', N'5B227-40040', N'邮件招标', N'M230253', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.4695', N'0.3239', N'0.1456', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8808', N'202312210062', N'GAMORA', N'6M449-40010', N'BRACKET-TAKEAWAY FRONT', N'6M449-40010', N'邮件招标', N'M230254', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5500', N'0.5634', N'-0.0134', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8809', N'202312210063', N'GAMORA', N'6M449-40011', N'BRACKET-TAKEAWAY INTERLOCK', N'6M449-40011', N'邮件招标', N'M230255', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.6985', N'0.6338', N'0.0647', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8810', N'202312210050', N'GAMORA', N'5B222-40153', N'BRACKET-SIDE REAR', N'5B222-40153', N'邮件招标', N'M230256', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'起和', N'2.9926', N'2.6761', N'0.3165', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8811', N'202312210051', N'GAMORA', N'5B222-40159', N'BRACKET-LINK 2', N'5B222-40159', N'邮件招标', N'M230257', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.8081', N'0.5211', N'0.2870', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8812', N'202312210064', N'GAMORA', N'5B222-00008', N'BRACKET DRIVE-FEED FRONT', N'5B222-00008', N'邮件招标', N'M230258', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'起和', N'1.4104', N'0.9859', N'0.4245', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8813', N'202312210065', N'GAMORA', N'5B227-00002', N'BRACKET DRIVE-FEED', N'5B227-00002', N'邮件招标', N'M230259', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'起和', N'0.9898', N'0.6831', N'0.3067', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8814', N'202312210066', N'GAMORA', N'5B227-40117', N'BRACKET HINGE SIDE', N'5B227-40117', N'邮件招标', N'M230260', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.7100', N'0.4648', N'0.2452', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8815', N'202312210053', N'GAMORA', N'5B227-40113', N'FRAME FRONT', N'5B227-40113', N'邮件招标', N'M230261', N'工程模', N'9', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'9.0416', N'6.4366', N'2.6050', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8816', N'202312210067', N'GAMORA', N'5B222-00009', N'BRACKET DRIVE-FUSER', N'5B222-00009', N'邮件招标', N'M230262', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'起和', N'1.5636', N'1.0789', N'0.4847', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8817', N'202312210068', N'GAMORA', N'5B222-00010', N'BRACKET DRIVE-EXIT', N'5B222-00010', N'邮件招标', N'M230263', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'起和', N'1.2500', N'0.9563', N'0.2937', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8818', N'202312210054', N'GAMORA', N'5B227-40094', N'FRAME-REAR', N'5B227-40094', N'邮件招标', N'M230264', N'工程模', N'9', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'12.5000', N'8.9296', N'3.5704', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8819', N'202312210069', N'GAMORA', N'5B222-40061', N'PLATE-GROUND DRIVE', N'5B222-40061', N'邮件招标', N'M230265', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.8002', N'0.5775', N'0.2227', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8820', N'202312210070', N'GAMORA', N'5B222-40066', N'PLATE-GROUND CONNECT CLEAN', N'5B222-40066', N'邮件招标', N'M230266', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.4321', N'0.2324', N'0.1997', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8821', N'202312210071', N'GAMORA', N'5B222-40067', N'PLATE-GROUND TENSION ITB', N'5B222-40067', N'邮件招标', N'M230267', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.7542', N'0.4028', N'0.3514', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8822', N'202312210072', N'GAMORA', N'5B222-40057', N'PLATE-GROUND GUIDE B', N'5B222-40057', N'邮件招标', N'M230268', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5078', N'0.2718', N'0.2360', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8823', N'202312210073', N'GAMORA', N'5B222-40056', N'PLATE-GROUND HV T1', N'5B222-40056', N'邮件招标', N'M230269', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5256', N'0.2915', N'0.2341', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8824', N'202312210074', N'GAMORA', N'5B222-40052', N'PLATE-GROUND CLEAN ITB', N'5B222-40052', N'邮件招标', N'M230270', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.6259', N'0.2930', N'0.3329', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8825', N'202312210075', N'GAMORA', N'5B222-40063', N'PLATE-GROUND YMC', N'5B222-40063', N'邮件招标', N'M230271', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5500', N'0.4746', N'0.0754', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8826', N'202312210055', N'GAMORA', N'5B222-40071', N'PLATE-ELECTRODE T2 SHAFT', N'5B222-40071', N'邮件招标', N'M230272', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.2779', N'0.1859', N'0.0920', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8827', N'202312210056', N'GAMORA', N'5B222-40077', N'PLATE-GROUND SAW C', N'5B222-40077', N'邮件招标', N'M230273', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.3722', N'0.2535', N'0.1187', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8828', N'202312210080', N'GAMORA', N'5B227-40141', N'PLATE-DUCT', N'5B227-40141', N'邮件招标', N'M230274', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'1.9500', N'1.4296', N'0.5204', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8829', N'202312210079', N'GAMORA', N'5B222-40162', N'BRACKET-REGI REAR', N'5B222-40162', N'邮件招标', N'M230275', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'起和', N'0.4036', N'0.3310', N'0.0726', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8830', N'202312210078', N'GAMORA', N'5B227-40140', N'BRACKET-AUGER', N'5B227-40140', N'邮件招标', N'M230276', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5172', N'0.4648', N'0.0524', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8831', N'202312210057', N'GAMORA', N'5B227-00014', N'SPRING-SKEW', N'5B227-00014', N'邮件招标', N'M230277', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.3526', N'0.2535', N'0.0991', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8832', N'202312210058', N'GAMORA', N'5B227-40311', N'BRACKET-HOLDER SPRING', N'5B227-40311', N'邮件招标', N'M230278', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5001', N'0.2958', N'0.2043', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8833', N'202312210059', N'GAMORA', N'5B227-40312', N'PLATE-HOOK', N'5B227-40312', N'邮件招标', N'M230279', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5003', N'0.2352', N'0.2651', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8834', N'202312210098', N'GAMORA', N'8J135-40038', N'BRACKET-LIFTING CST', N'8J135-40038', N'邮件招标', N'M230280', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'1.0011', N'0.6465', N'0.3546', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8835', N'202312210099', N'GAMORA', N'5B224-40009', N'PLATE TOP COLOR', N'5B224-40009', N'邮件招标', N'M230281', N'工程模', N'3', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'6.5800', N'4.2042', N'2.3758', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8836', N'202312210100', N'GAMORA', N'5B227-40320', N'PLATE LSU', N'5B227-40320', N'邮件招标', N'M230282', N'工程模', N'3', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'7.3664', N'4.7549', N'2.6115', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8837', N'202312210101', N'GAMORA', N'5B227-40321', N'PLATE LSU SIDE', N'5B227-40321', N'邮件招标', N'M230283', N'工程模', N'3', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'6.2200', N'4.2915', N'1.9285', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8838', N'202312210102', N'GAMORA', N'5B227-40322', N'PLATE-GUIDE CASSETTE L', N'5B227-40322', N'邮件招标', N'M230284', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'3.0024', N'1.9085', N'1.0939', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8839', N'202312210103', N'GAMORA', N'W9305-00001', N'ELECTRODE-CR', N'W9305-00001', N'邮件招标', N'M230285', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.5000', N'0.3239', N'0.1761', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8840', N'202312210097', N'BATGIRL', N'58D75-00005', N'FRAME-REAR H', N'58D75-00005', N'邮件招标', N'M230286', N'工程模', N'9', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'6.2997', N'4.5775', N'1.7222', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8841', N'202312210096', N'BATGIRL', N'58D75-00009', N'PLATE-SUPPORT SCAN LF H', N'58D75-00009', N'邮件招标', N'M230287', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'4.0500', N'3.0423', N'1.0077', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8842', N'202312210095', N'BATGIRL', N'57A37-00051', N'FRAME-FRONT', N'57A37-00051', N'邮件招标', N'M230288', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'4.5000', N'3.1972', N'1.3028', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8843', N'202312210094', N'BATGIRL', N'57A37-00056', N'PLATE-OPC', N'57A37-0005', N'邮件招标', N'M230289', N'工程模', N'2', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'3.0626', N'2.1268', N'0.9358', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8844', N'202312210093', N'BATGIRL', N'58D75-00010', N'GROUND-BRACKET SCF H', N'58D75-00010', N'邮件招标', N'M230290', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.6943', N'0.6690', N'0.0253', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8845', N'202312210092', N'BATGIRL', N'JC61-08373A', N'PLATE SUPPORT-REAR', N'JC61-08373A', N'邮件招标', N'M230291', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'1.5231', N'1.0423', N'0.4808', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8846', N'202312210091', N'BATGIRL', N'JC61-08372A', N'PLATE SUPPORT-RIGHT', N'JC61-08372A', N'邮件招标', N'M230292', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.7755', N'0.5352', N'0.2403', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8847', N'202312210090', N'BATGIRL', N'JC61-08379A', N'BRACKET-TAKE AWAY', N'JC61-08379A', N'邮件招标', N'M230293', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.3702', N'0.2535', N'0.1167', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8848', N'202312210089', N'BATGIRL', N'JC61-08375A', N'FRAME BASE', N'JC61-08375A', N'邮件招标', N'M230294', N'工程模', N'9', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'10.3704', N'7.6056', N'2.7648', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8849', N'202312210088', N'BATGIRL', N'JC61-08380A', N'BRACKET-JOINT', N'JC61-08380A', N'邮件招标', N'M230295', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.2927', N'0.2817', N'0.0110', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8850', N'202312210087', N'BATGIRL', N'61L35-00001', N'BRACKET FRAME-GND', N'61L35-00001', N'邮件招标', N'M230296', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.3683', N'0.3099', N'0.0584', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8851', N'202312210086', N'BATGIRL', N'58D75-00011', N'BRACKET DRIVE-FEED', N'58D75-00011', N'邮件招标', N'M230297', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'1.2473', N'0.8592', N'0.3881', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8852', N'202312210085', N'BATGIRL', N'JC61-08395A', N'BRACKET RAIL LEFT', N'JC61-08395A', N'邮件招标', N'M230298', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'1.1232', N'0.7465', N'0.3767', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8853', N'202312210084', N'BATGIRL', N'JC61-08396A', N'BRACKET RAIL RIGHT', N'JC61-08396A', N'邮件招标', N'M230299', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.9078', N'0.6901', N'0.2177', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8854', N'202312210083', N'BATGIRL', N'58D75-40073', N'BRACKET-LEVER JAM F', N'58D75-40073', N'邮件招标', N'M230300', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'新兴', N'0.6024', N'0.4155', N'0.1869', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8855', N'202312210082', N'BATGIRL', N'57A37-00057
57A37-00058', N'BRACKET-HANDLE FRONT L', N'57A37-0005757A37-00058', N'邮件招标', N'M230301', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.3552', N'0.2789', N'0.0763', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214946', N'8856', N'202312210081', N'BATGIRL', N'57A37-00059', N'BRACKET-HANDLE REAR', N'57A37-00059', N'邮件招标', N'M230302', N'连续模', N'1', N'1', N'2024/2/29', N'根据客户要求提供', N'瑞利杰', N'0.4005', N'0.2958', N'0.1047', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'214978', N'8857', N'202312230015', N'OP136B-PRO', N' 1401750 ', N'RSAG8.038.51161', N'冲压钣金', N'系统询价1401750中标供方--瑞利杰，请注意对接', N'M230303', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'6.5000', N'4.5000', N'5.4000', N'1.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215031', N'8858', N'202312250002', N'XYJ-1123202', N'0020104757', N'2023121669543', N'前板', N'系统招标', N'M230305', N'工程模', N'6', N'1', N'D+25', N'根据客户要求提供', N'客户', N'128.0000', N'136.5000', N'-8.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215091', N'8859', N'202312260036', N'汉江558', N'2372898', N'B04091408 ', N'压缩机后罩', N'关于汉江558新开压机后罩模具招标', N'M230304', N'工程模', N'5', N'1', N'D+25', N'根据客户要提供', N'客户', N'21.0000', N'21.7000', N'-0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215170', N'8860', N'202312260003', N'前板', N'0020104735', N'2023121569499
DES01024292/A.001
C9 Y10BLNL3ESU1', N'前板', N'系统招标', N'M230306', N'工程模', N'6', N'1', N'D+67', N'根据客户要求提供', N'客户', N'130.0000', N'139.0000', N'-9.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215170', N'8861', N'202312280004', N'门铰链加强板', N'0020104737', N'2023121569499
DES01087514/A.001
C9 Y10BLNL3ESU1', N'门铰链加强板', N'系统招标', N'M230307', N'连续模', N'1', N'1', N'D+51', N'根据客户要求提供', N'客户', N'4.6000', N'4.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215170', N'8862', N'202312260004', N'前板', N'0180100823', N'2023121168622
DES01114822/A.001
CGY 12L8TU1', N'前板', N'系统招标', N'M230308', N'工程模', N'5', N'1', N'D+65', N'根据客户要求提供', N'客户', N'77.5000', N'83.1000', N'-5.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215170', N'8863', N'202312260035', N'内胆底部', N'0120100252', N'023122169670
DES01130160/A.001', N'内胆底部', N'系统招标', N'M230309', N'工程模', N'3', N'1', N'待定', N'根据客户要求提供', N'客户', N'30.0000', N'30.0000', N'0.0000', NULL, N'暂停 董哥邮件正式通知后开模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215197', N'8864', N'202312280038', N'21276005XGW01', N'21276005XGW01', N'21276005XGW01', N'21276005XGW01', N'邮件', N'系统生成', N'连续模', N'1', N'67', N'24/01/20', N'0', N'客户', N'6.5000', N'0.0000', N'6.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215329', N'8865', N'202312290033', N'底板盖板', N'0020104736', N'2023121669529
DES01007739/A.001
C9 YF10BLNL3S', N'底板盖板', N'系统招标', N'M230310', N'工程模', N'3', N'1', N'D+60', N'根据客户要求提供', N'客户', N'12.5000', N'12.5000', N'0.0000', NULL, N'暂停，董哥邮件正式通知后开模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215329', N'8866', N'202312290034', N'后板', N'0180100825', N'2023121969620
DES01027504/A.001
C9 Y10BLNL3ESU1', N'后板', N'系统招标', N'M230311', N'工程模', N'4', N'1', N'D+60', N'根据客户要求提供', N'客户', N'30.0000', N'30.0000', N'0.0000', NULL, N'暂停，董哥邮件正式通知后开模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215329', N'8867', N'202312290035', N'前板', N'0020104761', N'2023121869545
DES01119155/A.001
EG100HBD176L', N'前板', N'系统招标', N'M230312', N'工程模', N'5', N'1', N'D+55', N'根据客户要求提供', N'客户', N'79.0000', N'76.8000', N'2.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215384', N'8868', N'202312300039', N'BD/BC-252', N'2373732', N'IMJ6370020020D2312000005-005', N'门加强铁', N'关于BD/BC-252项目钣金模具新开模招标', N'系统生成', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'7.7000', N'-7.7000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215384', N'8869', N'202312300040', N'BD/BC-252', N'2373730', N'IMJ6370020020D2312000005-004', N'箱底板', N'关于BD/BC-252项目钣金模具新开模招标', N'系统生成', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'10.8000', N'-10.8000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215429', N'8870', N'202401020001', N'BD/BC-252', N'2373732', N'IMJ6370020020D2312000005-005', N'门加强铁', N'关于BD/BC-252项目钣金模具新开模招标', N'M240001', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'8.8000', N'7.7000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215429', N'8871', N'202401020002', N'BD/BC-252', N'2373730', N'IMJ6370020020D2312000005-004', N'箱底板', N'关于BD/BC-252项目钣金模具新开模招标', N'M240002', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'12.9000', N'10.8000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215465', N'8872', N'202401030006', N'0020103734', N'0020103734', N'2023122069658
D00037336/A.001
CE0HU6E0H', N'外壳后U型', N'系统招标', N'M240003', N'工程模', N'4', N'1', N'D+70', N'根据客户要求提供', N'客户', N'115.0000', N'89.2000', N'25.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215465', N'8873', N'202401030009', N'0020101850', N'0020101850', N'2023121869556
DES01123520/A.001
CE0HU6E0H', N'外壳后U型1', N'系统招标', N'M240004', N'工程模', N'4', N'1', N'D+70', N'根据客户要求提供', N'客户', N'121.0000', N'95.3000', N'25.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215465', N'8874', N'202401030008', N'0020101863', N'0020101863', N'2023121869556
ES01123572/A.001
CE0HU6E0H', N'外壳后U型2', N'系统招标', N'M240005', N'工程模', N'4', N'1', N'D+70', N'根据客户要求提供', N'客户', N'115.0000', N'89.2000', N'25.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215592', N'8875', N'202401030012', N'1321466', N'1321466', N'RSAG8.038.9897', N'金属支架', N'系统询价', N'M240006', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'17.8000', N'10.8000', N'7.0000', N'4.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215593', N'8876', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215593', N'8877', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215593', N'8878', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215666', N'8879', NULL, N'水冷板三套', N'水冷板三套', N'水冷板三套', N'水冷板三套', N'邮件', N'系统生成', N'连续模', N'1', N'1', N'24/01/31', N'根据客户要求提供', N'客户', N'4.5000', NULL, N'4.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'215989', N'8880', N'202401150034', N'0180100822', N'0180100822', N'''2023120169000
DES01100880/A', N'定尺钢板', N'系统招标', N'M240007', N'连续模', N'1', N'1', N'D+45', N'根据客户要提供', N'客户', N'21.5000', N'21.0000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216102', N'8881', N'202401170054', N'VL7N', N'1321152', N'RSAG8.038.9887钣金散热小板 ', N'钣金散热小板 ', N'系统询价', N'M240008', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'4.5000', N'1.9000', N'2.6000', N'0.9500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216122', N'8882', N'202401120046', N'189门加强前240门加强前', N'L04052031
L04052032', N'L04052031
L04052032', N'门加强前', N'邮件', N'M240009', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'7.1000', N'-7.1000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216122', N'8883', N'202401120047', N'240门加强铁后', N'L04052033', N'L04052033', N'门加强铁后', N'邮件', N'M240010', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'0.0000', N'9.2000', N'-9.2000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216124', N'8884', N'202401180004', N'智炫干衣机', N'2377713', N'IMJ6370020008D2312000011-013', N'金属条', N'智炫干衣机第二批钣金模具', N'M240011', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.5000', N'5.7000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216124', N'8885', N'202401180005', N'智炫干衣机', N'2377769', N'IMJ6370020008D2312000011-014', N'连接板', N'智炫干衣机第二批钣金模具', N'M240012', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.5000', N'5.3000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8886', N'202401270005', N'F6H', N'1936945', N'1936945', N'支撑板', N'平度工厂F6H数控转钣金开模招标', N'M240013', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'7.9100', N'10.4000', N'-2.4900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8887', N'202401270006', N'F6H', N'1937176', N'1937176', N'密封板', N'平度工厂F6H数控转钣金开模招标', N'M240014', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.1640', N'3.2000', N'-0.0360', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8888', N'202401270007', N'F6H', N'1937455', N'1937455', N'支撑板', N'平度工厂F6H数控转钣金开模招标', N'M240015', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'6.5540', N'6.7000', N'-0.1460', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8889', N'202401270008', N'F6H', N'1937513', N'1937513', N'出风法兰边框', N'平度工厂F6H数控转钣金开模招标', N'M240016', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'4.2940', N'5.6000', N'-1.3060', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8890', N'202401270009', N'F6H', N'1937542', N'1937542', N'支撑件', N'平度工厂F6H数控转钣金开模招标', N'M240017', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.6500', N'7.0000', N'-1.3500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8891', N'202401270010', N'F6H', N'1951224', N'1951224', N'支撑板', N'平度工厂F6H数控转钣金开模招标', N'M240018', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'3.5256', N'4.6000', N'-1.0744', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8892', N'202401270011', N'F6H', N'2005782', N'2005782', N'支撑板', N'平度工厂F6H数控转钣金开模招标', N'M240019', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'1.6950', N'2.0000', N'-0.3050', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216561', N'8893', N'202401270012', N'F6H', N'2005783', N'2005783', N'卡勾', N'平度工厂F6H数控转钣金开模招标', N'M240020', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'1.7074', N'1.6000', N'0.1074', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216654', N'8894', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'216654', N'8895', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217119', N'8896', NULL, N'慢丝加工', N'慢丝加工', N'慢丝加工', N'冲头', N'邮件', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.6500', N'0.6500', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217119', N'8897', NULL, N'慢丝加工', N'慢丝加工', N'慢丝加工', N'模板冲头
冲头1
冲头2', N'邮件', N'系统生成', N'连续模', N'1', N'95', N'D+7', N'0', N'客户', N'1.6400', N'1.6400', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217124', N'8898', NULL, N'模板精铣加工', N'模板精铣加工', N'板精铣加工', N'模板精铣加工', N'邮件', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.4000', N'0.4000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8899', N'202402040060', N'SC-528 包1', N'2379511', N'L05050434', N'冷凝器风道挡板', N'关于SC-528可口可乐钣金模具招标1', N'M240021', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'待定', N'6.3000', N'7.2000', N'-0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8900', N'202402040061', N'SC-528 包1', N'2379501', N'L04112456', N'盖板', N'关于SC-528可口可乐钣金模具招标1', N'M240022', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'待定', N'6.0000', N'6.4000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8901', N'202402040062', N'SC-528 包1', N'2379492', N'L04112457', N'安装板', N'关于SC-528可口可乐钣金模具招标1', N'M240023', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'待定', N'13.9000', N'15.8000', N'-1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8902', N'202402040063', N'SC-528 包1', N'2379508', N'L04040540', N'箱底板', N'关于SC-528可口可乐钣金模具招标1', N'M240024', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'待定', N'16.8000', N'17.6000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8903', N'202402040058', N'SC-528 包2', N'2382866', N'L04112460', N'盖板', N'关于SC-528可口可乐钣金模具招标2', N'M240025', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'待定', N'3.9000', N'4.5000', N'-0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8904', N'202402040059', N'SC-528 包2', N'2382868', N'L04112459', N'风道挡板上', N'关于SC-528可口可乐钣金模具招标2', N'M240026', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'待定', N'17.6000', N'21.5000', N'-3.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8905', N'202402040053', N'SC-528 包3', N'2379503', N'L04052022', N'顶部加强铁', N'关于SC-528可口可乐钣金模具招标3', N'M240027', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'待定', N'11.1000', N'11.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8906', N'202402040054', N'SC-528 包3', N'2379489', N'L04052023', N'下前梁加强铁', N'关于SC-528可口可乐钣金模具招标3', N'M240028', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'待定', N'11.0000', N'11.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8907', N'202402040055', N'SC-528 包3', N'2379500', N'L04202396', N'风扇电机支架', N'关于SC-528可口可乐钣金模具招标3', N'M240029', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'待定', N'3.5000', N'3.7000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8908', N'202402040056', N'SC-528 包3', N'2379500', N'L04202396', N'风扇电机支架加强筋', N'关于SC-528可口可乐钣金模具招标3', N'M240030', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'待定', N'0.8000', N'0.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217168', N'8909', N'202402040057', N'SC-528 包3', N'2382934
2382935', N'L05110137
L05110136', N'导轨左右支架', N'关于SC-528可口可乐钣金模具招标3', N'M240031', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'待定', N'5.6000', N'5.4000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217386', N'8910', N'202402190001', N'上铰链', N'3406000480', N'上铰链', N'上铰链', N'邮件招标', N'M240032', N'工程模', N'3', N'1', N'D+20', N'根据客户要求提供', N'客户', N'3.0000', N'2.4000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217386', N'8911', N'202402190002', N'下铰链-1', N'3406001147', N'下铰链-1', N'下铰链-1', N'邮件招标', N'M240033', N'连续模', N'1', N'1', N'D+20', N'根据客户要求提供', N'客户', N'3.3000', N'4.3000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217386', N'8912', N'202402190003', N'下铰链-1附件', N'3406001147', N'下铰链-1
附件', N'下铰链-1附件', N'邮件招标', N'M240034', N'工程模', N'2', N'1', N'D+20', N'根据客户要求提供', N'客户', N'2.2000', N'2.0000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217506', N'8913', N'202402220010', N'1313469', N'1313469', N'底座连接支架\RSAG8.038.9680-01\ROH
', N'底座连接支架', N'BID20240218001', N'M240035', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'12.8000', N'17.2000', N'-4.4000', N'1.2500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217508', N'8914', N'202402220014', N'MJ-24023-2024年备份模第一批', N'H7D03910A', N'H7D03910A', N'左连接板', N'【招标】MJ-24023-2024年备份模第一批招标资料-B类钣金', N'M240036', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.0000', N'5.9000', N'-1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217508', N'8915', N'202402220015', N'MJ-24023-2024年备份模第一批', N'H7D03910A', N'H7D03910A', N'左连接板', N'【招标】MJ-24023-2024年备份模第一批招标资料-B类钣金', N'M240037', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.0000', N'5.9000', N'-1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217508', N'8916', N'202402220016', N'MJ-24023-2024年备份模第一批', N'H7B02179A', N'H7B02179A', N'左侧盖板', N'【招标】MJ-24023-2024年备份模第一批招标资料-B类钣金', N'M240038', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'7.6000', N'9.6000', N'-2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217508', N'8917', N'202402220017', N'MJ-24023-2024年备份模第一批', N'H7E01422A', N'H7E01422A', N'吊钩', N'【招标】MJ-24023-2024年备份模第一批招标资料-B类钣金', N'M240039', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'2.4000', N'2.9000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217508', N'8918', N'202402220018', N'MJ-24023-2024年备份模第一批', N'H7D08796A', N'H7D08796A', N'加强板', N'【招标】MJ-24023-2024年备份模第一批招标资料-B类钣金', N'M240040', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'1.4000', N'1.9000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217508', N'8919', N'202402220019', N'MJ-24023-2024年备份模第一批', N'H7D04528A', N'H7D04528A', N'水泵支架', N'【招标】MJ-24023-2024年备份模第一批招标资料-B类钣金', N'M240041', N'连续模', N'1', N'1', N'D+30', N'根据客户要求提供', N'客户', N'4.0000', N'5.6000', N'-1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217740', N'8920', N'202402280006', N'86X1EE', N'1322322 ', N'RSAG8.038.9932', N'OPS导轨支架', N'SRM 询报价XBJ20240226002', N'M240042', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'5.2000', N'4.4000', N'0.8000', N'1.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217740', N'8921', N'202402280007', N'86X1EE', N'1322323 ', N'RSAG8.038.9933', N'OPS导轨支架', N'SRM 询报价XBJ20240226002', N'M240043', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'5.2000', N'4.4000', N'0.8000', N'1.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217754', N'8922', N'202402280010', N'波轮650', N'2386624
2386625 ', N'X04010562
X04010563', N'后搭角', N'波轮650平台新开模招标12组', N'M240044', N'工程模', N'6', N'1', N'D+35', N'根据客户要求提供', N'客户', N'10.5000', N'11.2000', N'-0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217754', N'8923', N'202402280011', N'波轮650', N'2386627
2386626 ', N'X04010564
X04010565', N'前搭角', N'波轮650平台新开模招标12组', N'M240045', N'工程模', N'6', N'1', N'D+35', N'根据客户要求提供', N'客户', N'10.5000', N'11.6000', N'-1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217754', N'8924', N'202402280012', N'波轮650', N'2386628 ', N'X04010566', N'上连板', N'波轮650平台新开模招标12组', N'M240046', N'工程模', N'3', N'1', N'D+35', N'根据客户要求提供', N'客户', N'9.9000', N'10.2000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217754', N'8925', N'202402280013', N'波轮650', N'2386630', N'X04010567', N'下连板', N'波轮650平台新开模招标12组', N'M240047', N'工程模', N'3', N'1', N'D+35', N'根据客户要求提供', N'客户', N'8.1000', N'8.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217754', N'8926', N'202402280014', N'波轮650', N'2386648 ', N'X04030671', N'U型支架', N'波轮650平台新开模招标12组', N'M240048', N'工程模', N'4', N'1', N'D+35', N'根据客户要求提供', N'客户', N'9.2000', N'10.2000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217754', N'8927', N'202402280015', N'波轮650', N'2386649 ', N'X04030672', N'U型支架', N'波轮650平台新开模招标12组', N'M240049', N'工程模', N'4', N'1', N'D+35', N'根据客户要求提供', N'客户', N'9.8000', N'9.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217760', N'8928', N'202402280026', N'1465590', N'1465590', N'1465590', N'挂墙板', N'邮件招标1465590-挂墙板', N'M240050', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'5.8000', N'5.5000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217830', N'8929', N'202402290070', N'H100ZN', N'1322059', N'RSAG8.038.9924', N'内框角铁', N'邮件', N'M240051', N'连续模', N'1', N'1', N'D+17', N'根据客户要求提供', N'客户', N'1.4000', N'2.9000', N'-1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217830', N'8930', N'202402290071', N'H100ZN', N'1322060', N'RSAG8.038.9925', N'外框角铁', N'邮件', N'M240052', N'连续模', N'1', N'1', N'D+17', N'根据客户要求提供', N'客户', N'0.8000', N'1.2000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217830', N'8931', N'202402290072', N'H100ZN', N'1322064', N'RSAG8.038.9926', N'长边外框连接板', N'邮件', N'M240053', N'连续模', N'1', N'1', N'D+17', N'根据客户要求提供', N'客户', N'0.8000', N'1.9000', N'-1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217932', N'8932', NULL, NULL, N'顶板水室隔片', N'加工费', N'顶板水室隔片', N'邮件
泰安锐远 加工订单', N'系统生成', N'连续模', NULL, N'1', N'D+30', N'0', N'客户', N'8.7000', NULL, N'8.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217932', N'8933', NULL, NULL, N'DIBAN732模板', N'加工费', N'DIBAN732模板', N'邮件
泰安锐远 加工订单', N'系统生成', N'连续模', NULL, N'1', N'D+30', N'0', N'客户', N'5.8000', NULL, N'5.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217995', N'8934', N'202403020041', N'024022270736', N'0180100437', N'M31124E6849A~D', N'右侧板', N'系统', N'M240054', N'工程模', N'4', N'1', N'D+40', N'根据客户要求提供', N'客户', N'37.0000', N'34.6000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'217995', N'8935', N'202403020042', N'024022270736', N'0180100436', N'M31124E6850A~D', N'左侧板', N'系统', N'M240055', N'工程模', N'4', N'1', N'D+40', N'根据客户要求提供', N'客户', N'37.0000', N'34.6000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'218108', N'8936', N'202403050036', N'SC-528', N'2393844', N'L04080228 ', N'铰链安装板', N'邮件', N'M240056', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'客户', N'2.2000', N'1.8000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'218133', N'8937', N'202403060013', N'SC-620', N'2368320', N'L04051985', N'U型加强铁', N'关于SC-620新开加强铁模具招标', N'M240057', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'客户', N'12.8000', NULL, N'12.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'218133', N'8938', N'202403060014', N'SC-620', N'2368321', N'L04051984', N'620加强铁冲切', N'关于SC-620新开加强铁模具招标', N'M240058', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'1.2000', NULL, N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219242', N'8939', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219292', N'8940', N'202403090014', N'H7D03764A ', N'H7D03764A ', N'吊钩', N'吊钩', N'邮件', N'M240059', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'5.7000', N'5.3000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219292', N'8941', N'202403090015', N'左右压板', N'左右压板', N'左右压板', N'左右压板', N'邮件', N'M240060', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'利浩', N'1.6000', N'2.0000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219449', N'8942', N'202403120011', N'XYJ-1124022', N'0180100434', N'M31124E6937A-E', N'前板', N'系统招标2024022270737', N'M240061', N'工程模', N'5', N'1', N'65', N'根据客户要求提供', N'客户', N'58.9000', N'83.1000', N'-24.2000', NULL, N'量产处 :青岛胶南海尔洗衣机有限公司')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219580', N'8943', N'202403130065', N'100L5NE', N'1322284', N'金属支架\RSAG8.038.9929\中性', N'金属支架', N'邮件', N'M240062', N'工程模', N'3', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'3.8000', N'3.1000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219580', N'8944', N'202403130066', N'100L5NE', N'1322285', N'金属支架\RSAG8.038.9263-02\中性', N'金属支架', N'邮件', N'M240063', N'工程模', N'4', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'11.6000', N'9.2000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219580', N'8945', N'202403130068', N'100L5NE', N'1322286', N'金属支架\RSAG8.038.9931\中性', N'金属支架', N'邮件', N'M240064', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'5.0000', N'3.3000', N'1.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219580', N'8946', N'202403140014', N'55S7N', N'1404050', N'金属支架\RSAG8.038.51358\中性\ROH', N'金属支架', N'邮件', N'M240065', N'工程模', N'2', N'1', N'D+25', N'根据客户要求提供', N'瑞利杰', N'11.0000', N'8.3000', N'2.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'219791', N'8947', N'202403180038', N'1403982', N'1403982', N'底座连接支架
RSAG8.038.51354', N'底座连接支架', N'邮件招标', N'系统生成', N'连续模', N'1', N'1', N'D+25', N'根据客户要求提供', N'客户', N'8.5000', N'6.9000', N'1.6000', NULL, N'不含攻丝机')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'221145', N'8948', N'202403250032', N'2382570', N'2382570', N'出风口', N'出风口', N'平度工厂屋顶机钣金开模招标', N'M240066', N'工程模', N'2', N'1', N'D+30', N'100', N'客户', N'6.0000', N'7.0000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'221145', N'8949', N'202403250033', N'2382573', N'2382573', N'出风口', N'出风口', N'平度工厂屋顶机钣金开模招标', N'M240067', N'工程模', N'2', N'1', N'D+30', N'100', N'客户', N'6.0000', N'7.0000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'221145', N'8950', N'202403250034', N'2394279', N'2394279', N'电气盒盖', N'电气盒盖', N'平度工厂屋顶机钣金开模招标', N'M240068', N'工程模', N'2', N'1', N'D+30', N'100', N'客户', N'3.8000', N'3.8000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'221145', N'8951', N'202403250035', N'2393990', N'2393990', N'面板', N'面板', N'平度工厂屋顶机钣金开模招标', N'M240069', N'连续模', N'1', N'1', N'D+30', N'100', N'客户', N'2.2000', N'2.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'221145', N'8952', N'202403250036', N'2393993', N'2393993', N'密封板', N'密封板', N'平度工厂屋顶机钣金开模招标', N'M240070', N'连续模', N'1', N'1', N'D+30', N'100', N'客户', N'2.2000', N'2.6000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'221145', N'8953', N'202403250037', N'2381135', N'2381135', N'隔板部件', N'隔板部件', N'平度工厂屋顶机钣金开模招标', N'M240071', N'工程模', N'2', N'1', N'D+30', N'100', N'客户', N'1.4000', N'1.4000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'221145', N'8954', N'202403250038', N'2382593', N'2382593', N'密封板', N'密封板', N'平度工厂屋顶机钣金开模招标', N'M240072', N'工程模', N'2', N'1', N'D+30', N'100', N'客户', N'4.6000', N'5.2000', N'-0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222339', N'8955', N'202403270019', N' P75', N'1322729', N'RSAG8.038.9949', N'P75光源上盖', N'系统询价', N'M240073', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.3000', N'2.4000', N'1.9000', N'3.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222339', N'8956', N'202403270020', N' P75', N'1322730', N'RSAG8.038.9950', N'P75光源侧盖', N'系统询价', N'M240074', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.5000', N'1.9000', N'2.6000', N'3.6000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222528', N'8957', N'202403300021', N'1322887', N'1322887', N'1322887', N'照明主盖板 ', N'询价XBJ20240327012', N'M240075', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'9.5000', N'5.8000', N'3.7000', N'5.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222528', N'8959', N'202403300023', N'1322889', N'1322889', N'1322889', N' M1反射镜弹片（下）', N'询价XBJ20240327012', N'M240076', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'8.5000', N'2.9000', N'5.6000', N'1.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222528', N'8960', N'202403300024', N'1322891', N'1322891', N'1322891', N'光导管弹片', N'询价XBJ20240327012', N'M240077', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'8.5000', N'2.9000', N'5.6000', N'0.8300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222528', N'8961', N'202403300025', N'1322892', N'1322892', N'1322892', N'光导管挡片', N'询价XBJ20240327012', N'M240078', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.7000', N'1.6000', N'3.1000', N'1.1500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222528', N'8962', N'202403300026', N'1322890', N'1322890', N'1322890', N'光导管铁衣', N'询价XBJ20240327012', N'M240079', N'连续模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'13.0000', N'5.4000', N'7.6000', N'0.9600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222690', N'8963', N'202404020042', N'2394208', N'2394208', N'2394208', N'2394208', N'邮件', N'M240080', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'0.0000', N'0.8000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'222996', N'8964', N'202404090026', N'支架', N'0160100034', N'支架', N'支架', N'2024032171353', N'M240082', N'工程模', N'3', N'1', N'D+45', N'72', N'客户', N'3.0000', N'2.4000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223007', N'8965', N'202404090036', N'前板', N'020104692', N'020104692', N'前板', N'2024032171389', N'M240081', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'77.5000', N'78.2000', N'-0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223224', N'8966', N'202404110045', N'1322855', N'1322855', N'RSAG8.038.9955', N'金属支架', N'询价邮件议价', N'M240083', N'工程模', N'2', N'1000', N'D+25', N'10', N'瑞利杰', N'11.0000', N'11.0000', N'0.0000', N'38.1500', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223224', N'8967', N'202404110046', N'1322858', N'1322858', N'RSAG8.038.9956', N'金属支架', N'询价邮件议价', N'M240084', N'工程模', N'3', N'1000', N'D+25', N'10', N'瑞利杰', N'13.0000', N'13.0000', N'0.0000', N'35.3500', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223224', N'8968', N'202404110047', N'1322864', N'1322864', N'RSAG8.038.9959', N'金属支架', N'询价邮件议价', N'M240085', N'工程模', N'2', N'1000', N'D+25', N'10', N'瑞利杰', N'4.0000', N'4.0000', N'0.0000', N'12.0000', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223224', N'8969', N'202404110048', N'1322865', N'1322865', N'RSAG8.038.9960', N'金属支架', N'询价邮件议价', N'M240086', N'工程模', N'2', N'1000', N'D+25', N'10', N'瑞利杰', N'8.0000', N'8.0000', N'0.0000', N'18.6700', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223224', N'8970', N'202404110049', N'1322866', N'1322866', N'RSAG8.038.9961', N'金属支架', N'询价邮件议价', N'M240087', N'工程模', N'2', N'1000', N'D+25', N'10', N'瑞利杰', N'5.7000', N'5.7000', N'0.0000', N'19.5600', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223224', N'8971', N'202404110050', N'1322867', N'1322867', N'RSAG8.038.9962', N'金属支架', N'询价邮件议价', N'M240088', N'工程模', N'2', N'1000', N'D+25', N'10', N'瑞利杰', N'6.0000', N'6.0000', N'0.0000', N'17.3600', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223224', N'8972', N'202404110051', N'1322997', N'1322997', N'RSAG8.038.9974', N'金属支架', N'询价邮件议价', N'M240089', N'工程模', N'2', N'1000', N'D+25', N'10', N'瑞利杰', N'5.3000', N'5.3000', N'0.0000', N'12.8000', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223227', N'8973', N'202404120029', N' 110UX(0001)', N'1405661', N'RSAG8.038.51421', N'扩散板支撑板-左右侧', N'询价', N'M240097', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'8.0000', N'0.2000', N'7.8000', N'118.0000', N'模具：简易模+数控有业务费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223227', N'8974', N'202404120030', N' 110UX(0001)', N'1405657', N'RSAG8.038.51419', N'扩散板支撑板-天侧', N'询价', N'M240098', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'8.0000', N'0.2000', N'7.8000', N'121.0000', N'模具：简易模+数控有业务费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223227', N'8975', N'202404120031', N' 110UX(0001)', N'1405659', N'RSAG8.038.51420', N'扩散板支撑板-地侧', N'询价', N'M240099', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'8.0000', N'0.2000', N'7.8000', N'121.0000', N'模具：简易模+数控有业务费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223227', N'8976', N'202404120032', N' 110UX(0001)', N'1406079', N'RSAG8.038.51444', N'屏蔽罩', N'询价', N'M240100', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'11.0000', N'6.2300', N'4.7700', N'22.0000', N'模具：简易模+数控')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223228', N'8977', N'202404130011', N'K516WM10KG（白俄罗斯）', N'0020104458', N'M21124E7158A~E', N'前板', N'2024032171379', N'M240090', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'72.0000', N'72.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223305', N'8978', N'202404150034', N'0160100023', N'0160100023', N'M21124E7167A', N'门铰链加强板', N'2024040271573', N'M240091', N'连续模', N'1', N'1', N'D+45', N'72', N'客户', N'8.9000', N'7.4000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223305', N'8979', N'202404150035', N'0160100024', N'0160100024', N'M21124E7166A~F', N'主控板', N'2024040271573', N'M240092', N'工程模', N'6', N'1', N'D+50', N'72', N'客户', N'32.0000', N'32.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223307', N'8980', N'202404150038', N'FY24Q3 Repeat tooling', N'JC61-04994A', N'PLATE-ELECTRODE SR

', N'JC61-04994A', N'邮件', N'M240093', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.3413', N'0.2800', N'0.0613', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223307', N'8981', N'202404150039', N'FY24Q3 Repeat tooling', N'JC70-00578A', N'ELECTRODE-CHARGE', N'JC70-00578A', N'邮件', N'M240094', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.5538', N'0.3700', N'0.1838', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223307', N'8982', N'202404150040', N'FY24Q3 Repeat tooling', N'JC70-00579A', N'ELECTRODE-DR', N'JC70-00579A', N'邮件', N'M240095', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.6888', N'0.4500', N'0.2388', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223307', N'8983', N'202404150042', N'FY24Q3 Repeat tooling', N'JC61-05679A
JC61-05680A', N'PLATE-BLADE UPPER L

PLATE-BLADE UPPER R

', N'JC61-05679AJC61-05680A', N'邮件', N'M240096', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.6024', N'0.3400', N'0.2624', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223324', N'8984', N'202404150047', N'大直径53L加强件', N'2399941
2399942', N'X04010576
X04010577', N'加强件/左上 右上', N'大直径53L加强件组件新开模具招标', N'M240101', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'14.2000', N'13.0000', N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223324', N'8985', N'202404150048', N'大直径53L加强件', N'2399943
2399944', N'X04010578
X04010579', N'加强件/左下 右下', N'大直径53L加强件组件新开模具招标', N'M240102', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'25.8000', N'23.3000', N'2.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223371', N'8986', N'202404160034', N'85E3N(0002)', N'1405832', N'底座连接支架\RSAG8.038.51428-01\ROH', N'底座连接支架', N'BID20240409001', N'M240103', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'18.0000', N'26.6000', N'-8.6000', N'2.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223427', N'8987', NULL, NULL, N'冲头', N'冲头', N'冲头', N'邮件', N'系统生成', N'连续模', N'1', N'1', N'2024/4/22', N'0', N'客户', N'0.4500', N'0.4500', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223502', N'8988', N'202404180002', N'AN_00167742', N'AN_00167742', N'AN_00167742', N'AN_00167742', N'邮件', N'M240104', N'连续模', N'1', N'1', N'D+25', N'100', N'瑞利杰', N'12.0000', N'11.7000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'223725', N'8989', N'202404220035', N'XYJ-1124048', N'0030103520', N'内桶料片', N'M31124E7218A~B', N'2024041271790', N'M240105', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'29.0000', N'20.9000', N'8.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224182', N'8990', N'202404280018', N'XYJ-1124051', N'0020104803', N'M21124E7250A~E', N'外壳后U型', N'2024041771914', N'M240106', N'工程模', N'5', N'1', N'D+60', N'100', N'客户', N'131.0000', N'132.4000', N'-1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224333', N'8991', N'202404300070', N'TSΦ5 SUS SENSOR _ 2 DIES _ 毛细管', N'TSΦ5 SUS SENSOR _ 2 DIES _ 毛细管', N'TSΦ5 SUS SENSOR _ 2 DIES _ 毛细管', N'TSΦ5 SUS SENSOR _ 2 DIES _ 毛细管', N'邮件', N'L240001', N'连续模', N'1', N'2', N'D+7', N'0', N'客户', N'0.2000', N'0.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224333', N'8992', N'202404300071', N'TSΦ5 SUS SENSOR _ 2 DIES _ 注入口', N'TSΦ5 SUS SENSOR _ 2 DIES _ 注入口', N'TSΦ5 SUS SENSOR _ 2 DIES _ 注入口', N'TSΦ5 SUS SENSOR _ 2 DIES _ 注入口', N'邮件', N'L240002', N'连续模', N'1', N'2', N'D+7', N'0', N'客户', N'0.2000', N'0.2000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224333', N'8993', N'202404300072', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 毛细管', N'邮件', N'L240003', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.1000', N'0.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224333', N'8994', N'202404300073', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 注入口', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 注入口', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 注入口', N'TSΦ5.8 SUS SENSOR _ 2 DIES _ 注入口', N'邮件', N'L240004', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.1000', N'0.1000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224336', N'8995', N'202404300079', N'XYJ-1124062', N'0030103583', N'80扩容12KG', N'内桶料片', N'2024041171737', N'M240107', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'31.3000', N'22.5000', N'8.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224342', N'8996', N'202404300081', N'XYJ-1124059YD', N'0030101509', N'HWM70-678E CKD 印度', N'箱体（展开图）', N'2023111468445', N'M240108', N'工程模', N'2', N'1', N'D+60', N'30', N'客户', N'43.0000', N'43.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224454', N'8997', N'202405060026', N'1320672', N'1320672', N'RSAG8.038.50957', N'转轴支架 ', N'Y邮件', N'M240109', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'8.6000', N'7.2560', N'1.3440', N'8.5000', N'外购件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224513', N'8998', N'202405070022', N'FY24_Q3 Repeat tooling', N'W1103-40012', N'W1103-40012', N'W1103-40012', N'邮件', N'M240110', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.5002', N'0.2300', N'0.2702', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224856', N'8999', N'202405130024', N'大直径53L', N'2399848', N'IMJ6370020008D2404000019-012', N'隔热板', N'大直径53L隔热板开模招标', N'M240111', N'工程模', N'2', N'1', N'D+25', N'100', N'客户', N'2.4000', N'2.4000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224946', N'9000', N'202405150029', N'XYJ-1124065', N'0160100016', N'M31124E7348A~D', N'侧板右', N'2024042972166', N'M240112', N'工程模', N'4', N'1', N'D+40', N'63', N'客户', N'44.0000', N'49.5000', N'-5.5000', NULL, N'量产处 ：青岛胶南海尔洗衣机有限公司')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224946', N'9001', N'202405150030', N'XYJ-1124065', N'0160100015', N'M31124E7349A~C', N'侧板左', N'2024042972166', N'M240113', N'工程模', N'3', N'1', N'D+40', N'63', N'客户', N'32.0000', N'34.6000', N'-2.6000', NULL, N'量产处 ：青岛胶南海尔洗衣机有限公司')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9002', N'202405150068', N'Heroes[IAAN]', N'7D9S8-40024', N'PLATE-GROUND T1 M', N'7D9S8-40024', N'邮件', N'M240114', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.5400', N'0.3900', N'0.1500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9003', N'202405150067', N'Heroes[IAAN]', N'7D9S8-40025', N'PLATE-GROUND T1 C', N'7D9S8-40025', N'邮件', N'M240115', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.6000', N'0.4100', N'0.1900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9004', N'202405150061', N'Heroes[IAAN]', N'7D9Q0-00002', N'BRACKET DRIVE-MAIN MID', N'7D9Q0-00002', N'邮件', N'M240116', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'3.1000', N'2.2400', N'0.8600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9005', N'202405150060', N'Heroes[IAAN]', N'7D9Q0-00003', N'BRACKET DRIVE-MAIN FRONT', N'7D9Q0-00003', N'邮件', N'M240117', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'3.8000', N'2.7600', N'1.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9006', N'202405150074', N'Heroes[IAAN]', N'7D9S8-00002', N'BRACKET-MOTOR', N'7D9S8-00002', N'邮件', N'M240118', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.4200', N'0.2800', N'0.1400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9007', N'202405150072', N'Heroes[IAAN]', N'7D9S8-00001', N'BRACKET DRIVE-FUSER EXIT', N'7D9S8-00001', N'邮件', N'M240119', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'2.0000', N'2.2000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9008', N'202405150073', N'Heroes[IAAN]', N'7D9Q0-60027', N'PLATE-SUPPORT FUSER C', N'7D9Q0-60027', N'邮件', N'M240120', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'2.4400', N'2.5500', N'-0.1100', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9009', N'202405150063', N'Heroes[IAAN]', N'7D9U2-40007', N'GUIDE-INPUT', N'7D9U2-40007', N'邮件', N'M240121', N'连续模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'0.9500', N'0.4500', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9010', N'202405150069', N'Heroes[IAAN]', N'7D9U2-40033', N'GROUND-INLET GUIDE', N'7D9U2-40033', N'邮件', N'M240122', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.5000', N'0.2800', N'0.2200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9011', N'202405150070', N'Heroes[IAAN]', N'7D9U2-40008', N'FRAME FUSER-FRONT', N'7D9U2-40008', N'邮件', N'M240123', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'1.2500', N'0.9900', N'0.2600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9012', N'202405150071', N'Heroes[IAAN]', N'7D9U2-40005', N'FRAME FUSER-MAIN', N'7D9U2-40005', N'邮件', N'M240124', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'1.1800', N'1.1500', N'0.0300', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9013', N'202405150062', N'Heroes[IAAN]', N'7D9U2-00001', N'PLATE-SUPPORT FUSER', N'7D9U2-00001', N'邮件', N'M240125', N'工程模', N'2', N'1', N'D+25', N'10', N'新兴', N'2.9500', N'3.1100', N'-0.1600', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'224974', N'9014', N'202405150064', N'Heroes[IAAN]', N'7D9S9-00003', N'PLATE SUPPORT FUSER', N'7D9S9-00003', N'邮件', N'M240126', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'3.4000', N'2.8300', N'0.5700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225061', N'9015', N'202405170025', N'VL7N Pro', N'1323454', N'RSAG8.038.9979', N'金属支架', N'系统', N'M240127', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'14.5000', N'6.0000', N'8.5000', N'4.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225189', N'9016', N'202405200052', N'北美818项目', N'2405591', N'B04191621', N'门限位块', N'关于北美818项目新开模招标3组- -箱底顶板和限位块', N'M240128', N'工程模', N'2', N'1', N'D+25', N'100', N'客户', N'2.0000', N'1.9000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225189', N'9017', N'202405200053', N'北美818项目', N'2405413', N'B04041538', N'箱底顶板', N'关于北美818项目新开模招标3组- -箱底顶板和限位块', N'M240129', N'工程模', N'6', N'1', N'D+25', N'100', N'客户', N'38.0000', N'37.5000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225467', N'9018', N'202405250025', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件', N'L240005', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.1600', N'0.1600', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225467', N'9019', N'202405250026', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件', N'L240006', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.1600', N'0.1600', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225467', N'9020', N'202405250027', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件', N'L240007', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.1600', N'0.1600', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225467', N'9021', N'202405250028', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件', N'L240008', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.1600', N'0.1600', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225486', N'9022', N'202405250044', N'日本五门项目11组 ', N'2401274', N'B04111564', N'控制板盒盖', N'关于日本五门项目新开模具招标11组- -钣金', N'M240130', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'10.3000', N'10.2000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225486', N'9023', N'202405250045', N'日本五门项目11组 ', N'2401027', N'B04131346', N'接水槽', N'关于日本五门项目新开模具招标11组- -钣金', N'M240131', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'11.7000', N'13.6000', N'-1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'225588', N'9024', N'202405280015', N'1281949', N'1281949', N'RSAG8.038.9120\\黑\\ROH', N'后壳', N'邮件', N'M240132', N'工程模', N'6', N'1', N'D+25', N'10', N'利浩', N'46.3000', N'57.7000', N'-11.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226734', N'9025', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226776', N'9026', N'202405310014', N'1323928', N'1323928', N'RSAG8.038.9986\中性\ROH', N'金属支架', N'系统询价XBJ20240527030', N'M240133', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'8.2000', N'6.6000', N'1.6000', N'9.8500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226776', N'9027', N'202405310015', N'1323929', N'1323929', N'RSAG8.038.9987\中性\ROH', N'金属支架', N'系统询价XBJ20240527030', N'M240134', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'7.5000', N'6.1000', N'1.4000', N'6.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226776', N'9028', N'202405310016', N'1323931', N'1323931', N'RSAG8.038.9989\中性\ROH', N'金属支架', N'系统询价XBJ20240527030', N'M240135', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'8.8000', N'7.4000', N'1.4000', N'9.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226780', N'9029', N'202405310012', N'003088001', N'003088001', N'C637484970001', N'COVER- TACHO (Prefer:001464001)', N'邮件', N'M240140', N'连续模', N'1', N'1', N'D+25', N'500', N'瑞利杰', N'3.1000', N'3.1000', N'0.0000', N'0.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226815', N'9030', N'202406010012', N'XYJ-1124052', N'0020104805', N'M21124E7564A', N'后背盖板', N'2024041771914', N'M240136', N'连续模', N'1', N'1', N'D+50', N'100', N'客户', N'3.6000', N'3.3000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226817', N'9031', N'202406010014', N'N1V开端板', N'2410572', N'N1V01/R00.04.01.01-01', N'右端板', N'平度N1V开端板钣金模具招标', N'M240137', N'连续模', N'1', N'1', N'24.06.30', N'100', N'客户', N'3.1500', N'2.7000', N'0.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226817', N'9032', N'202406010015', N'N1V开端板', N'2410573', N'N1V01/R00.04.01.01-02', N'右端板', N'平度N1V开端板钣金模具招标', N'M240138', N'连续模', N'1', N'1', N'24.06.30', N'100', N'客户', N'4.9500', N'4.3000', N'0.6500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226817', N'9033', N'202406010017', N'N1V开端板', N'2410575', N'N1V01/R00.04.01.01-03', N'右端板', N'平度N1V开端板钣金模具招标', N'M240139', N'连续模', N'1', N'1', N'24.06.30', N'100', N'客户', N'4.5000', N'3.8000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226937', N'9034', N'202406030025', N'7D9Q0-00001', N'7D9Q0-00001', N'7D9Q0-00001', N'7D9Q0-00001', N'邮件招标', N'M240143', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'5.1000', N'4.1600', N'0.9400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226937', N'9035', N'202406030026', N'5B227-40042', N'5B227-40042', N'5B227-40042', N'5B227-40042', N'邮件招标', N'M240144', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'1.1396', N'0.7000', N'0.4396', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226965', N'9036', N'202406040002', N'XYJ-1124092', N'0030103981', N'XQS100-MBED686
DES01230283/A.002', N'内桶料片', N'2024053172800', N'M240141', N'工程模', N'2', N'1', N'D+35', N'200', N'客户', N'28.8000', N'25.4000', N'3.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'226965', N'9037', N'202406040001', N'XYJ-1124091', N'0030103982', N'XQS100-MBED686
DES01225124/A.001', N'法兰盘', N'2024053172800', N'M240142', N'工程模', N'3', N'1', N'D+35', N'150', N'客户', N'16.2000', N'9.8000', N'6.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228556', N'9038', N'202406170030', N'XYJ-1124100', N'0020101615', N'C8 HDN14L5EU1
DES01296482/A', N'过滤器门盖', N'2024052172615', N'M240148', N'工程模', N'3', N'1', N'D+35', N'30', N'客户', N'3.6500', N'4.1000', N'-0.4500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228556', N'9039', N'202406170031', N'XWJ-1124013', N'0120102244', N'CDIH1L949
DES01314826/A.001', N'内胆顶部', N'2024052772712', N'M240149', N'工程模', N'3', N'1', N'D+45', N'30', N'客户', N'47.5000', N'42.2000', N'5.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228598', N'9040', N'202406180032', N'1407404', N'1407404', N'RSAG8.038.51595', N'底座连接支架', N'BID20240611001', N'M240145', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'6.8500', N'14.0000', N'-7.1500', N'3.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228681', N'9041', N'202406190031', N'1407576', N'1407576', N'RSAG8.038.51611-01\ROH
', N'底座连接支架', N'XBJ20240617009', N'M240146', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'3.6200', N'8.1000', N'-4.4800', N'0.9500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228681', N'9042', N'202406190032', N'1407574', N'1407574', N'RSAG8.038.51610-01\ROH
', N'底座连接支架', N'XBJ20240617009', N'M240147', N'连续模', N'1', N'0', N'D+25', N'10', N'瑞利杰', N'7.0000', N'9.4000', N'-2.4000', N'1.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228727', N'9043', N'202406200016', N'004401174000440117410044011742', N'0044011740
0044011741
0044011742', N'面板组件', N'面板组件', N'邮件', N'M240150', N'连续模', N'1', N'1', N'D+25', N'100', N'瑞利杰', N'0.0000', N'10.8000', N'-10.8000', NULL, N'"0" 代表免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228748', N'9044', N'202406200052', N'XWJ-1124014GEA', N'0120103912', N'MY1124E7745A~E', N'装饰罩', N'2024060773039', N'M240151', N'工程模', N'5', N'1', N'D+35', N'50', N'客户', N'48.0000', N'32.3000', N'15.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'228748', N'9045', N'202406200053', N'XWJ-1124014GEA', N'0120103913', N'MY1124E7746A~E', N'装饰罩', N'2024060773041', N'M240152', N'工程模', N'5', N'1', N'D+35', N'50', N'客户', N'53.0000', N'43.9000', N'9.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229061', N'9046', N'202406260176', N'1407628', N'1407628', N'金属支架\RSAG8.038.51614\中性\Z\ROH', N'金属支架', N'XBJ20240624026', N'M240153', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'5.9000', N'9.3000', N'-3.4000', N'2.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229061', N'9047', N'202406260177', N'1407629', N'1407629', N'金属支架\RSAG8.038.51615\中性\Y\ROH', N'金属支架', N'XBJ20240624026', N'M240154', N'工程模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'5.9000', N'9.3000', N'-3.4000', N'2.3000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229061', N'9048', N'202406260178', N'1407630', N'1407630', N'金属支架\RSAG8.038.51616\中性\ROH', N'金属支架', N'XBJ20240624026', N'M240155', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'2.5000', N'4.2000', N'-1.7000', N'0.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229089', N'9049', N'202406270011', N'1407671', N'1407671', N'底座连接支架\RSAG8.038.51666-01\ROH
', N'底座连接支架', N'BID20240620007', N'M240156', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'20.0000', N'18.9000', N'1.1000', N'1.8000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229398', N'9050', N'202407020024', N'W4A+W6C', N'2403283', N'KJW0060119', N'电器盒', N'平度工厂W4A+W6C开钣金模具B招标', N'M240157', N'工程模', N'5', N'1', N'D+35', N'100', N'客户', N'13.5000', N'14.3000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229398', N'9051', N'202407020025', N'W4A+W6C', N'2409475', N'KJW0000674', N'连接板', N'平度工厂W4A+W6C开钣金模具B招标', N'M240158', N'工程模', N'5', N'1', N'D+35', N'100', N'客户', N'7.6000', N'8.0000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229398', N'9052', N'202407020026', N'W4A+W6C', N'2414862', N'KJW0000681', N'安装板', N'平度工厂W4A+W6C开钣金模具B招标', N'M240159', N'工程模', N'5', N'1', N'D+35', N'100', N'客户', N'15.4000', N'16.4000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229398', N'9053', N'202407020027', N'W4A+W6C', N'2414864', N'KJW0100186', N'右端板', N'平度工厂W4A+W6C开钣金模具B招标', N'M240160', N'工程模', N'3', N'1', N'D+35', N'100', N'客户', N'6.5000', N'7.0000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229423', N'9054', N'202407020062', N'治具', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件', N'L240009', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.0600', N'0.0200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229423', N'9055', N'202407020063', N'治具', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PECO Φ7.95 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件', N'L240010', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.0600', N'0.0200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229423', N'9056', N'202407020064', N'治具', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 毛细管_25型', N'治具', N'邮件', N'L240011', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.0600', N'0.0200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229423', N'9057', N'202407020065', N'治具', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'PTS Φ8 SUS SENSOR _ 4 DIES _ 注入口_25型', N'治具', N'邮件', N'L240012', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.0600', N'0.0200', N'0.0400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229564', N'9058', N'202407050023', N'XYJ-1124107', N'0030101890', N'0030101890', N'内桶料片', N'2024062673345', N'M240161', N'连续模', N'1', N'1', N'D+45', N'30', N'客户', N'18.0000', N'13.0000', N'5.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229686', N'9059', N'202407080014', N'IMJ6370020008D2404000013-003', N'2401204', N'X04010584', N'箱体', N'日本热泵箱体模具开模招标', N'M240162', N'工程模', N'4', N'1', N'D+45', N'100', N'待定', N'115.0000', N'85.0000', N'30.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229817', N'9060', N'202407100014', N'大直径出口12kg', N'2416145', N'X04030607', N'内筒前盖', N'大直径出口12kg内筒前后盖开模', N'M240163', N'工程模', N'4', N'1', N'D+35', N'100', N'待定', N'29.9000', N'28.6000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'229817', N'9061', N'202407100015', N'大直径出口12kg', N'2416155', N'X04030608', N'内筒后盖', N'大直径出口12kg内筒前后盖开模', N'M240164', N'工程模', N'3', N'1', N'D+35', N'100', N'待定', N'33.6000', N'34.1000', N'-0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'231735', N'9062', N'202407270084', N'汉江项目', N'2423199', N'B04051481-A', N'IMJ6370020023D2407000019-001', N'关于汉江项目新开门加强铁模具招标', N'M240165', N'连续模', N'1', N'1', N'D+22', N'100', N'客户', N'9.2000', N'7.8000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'231890', N'9063', N'202407300043', N' 青海湖', N'2417028', N'L04052098', N'底部U型加强', N'邮件', N'M240166', N'工程模', N'4', N'1', N'2024/8/31', N'100', N'待定', N'15.7000', N'11.8000', N'3.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232018', N'9064', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232018', N'9065', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232112', N'9066', N'202408050011', N'107400012', N'#2100 VR-SC PLP', N'#2100 VR-SC PLP', N'链条片', N'邮件招标', N'M240167', N'连续模', N'1', N'1', N'D+25', N'0', N'客户', N'1.4500', N'1.3000', N'0.1500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232112', N'9067', N'202408050012', N'107410012', N'#2100 VR-SC RLP', N'#2100 VR-SC RLP', N'链条片', N'邮件招标', N'M240168', N'连续模', N'1', N'1', N'D+25', N'0', N'客户', N'1.3500', N'1.2000', N'0.1500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232246', N'9068', N'202408070012', N'XYJ-1124123', N'0030103553', N'
NB500扩容
DES01371404/A', N'内桶料片', N'''2024072673929', N'M240169', N'工程模', N'2', N'1', N'D+40', N'30', N'客户', N'29.0000', N'19.0000', N'10.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232267', N'9069', N'202408070021', N'防水罩', N'837020023400', N'837020023400', N'防水罩', N'邮件', N'M240170', N'工程模', N'3', N'1', N'D+30', N'根据客户要求提供', N'瑞利杰', N'0.0000', N'5.5000', N'-5.5000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232322', N'9070', N'202408080024', N'法兰盘', N'2424920', N'X04030716', N'法兰盘', N'10公斤端降本项目- -新开模法兰盘招标', N'M240171', N'工程模', N'3', N'1', N'D+25', N'100', N'待定', N'9.0400', N'5.9000', N'3.1400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232467', N'9071', N'202408100027', N'XYJ-1124128', N'0020104856', N'XQG100-HLD639H
DES01359592/A.001', N'烘干装置上壳', N'2024073074020', N'M240172', N'工程模', N'5', N'1', N'D+50', N'30', N'客户', N'19.8000', N'15.8000', N'4.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232467', N'9072', N'202408100028', N'XYJ-1124128', N'0020104857', N'XQG100-HLD639H
DES01359591/A.001', N'烘干装置下壳', N'2024073074020', N'M240173', N'工程模', N'5', N'1', N'D+50', N'30', N'客户', N'22.5000', N'19.5000', N'3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232649', N'9073', N'202408140017', N'XYJ-1124134', N'0180100869', N'CGS12YTGBLCU1
DES01323413/A.002', N'侧板', N'2024073173646', N'M240174', N'工程模', N'4', N'1', N'D+53', N'200', N'客户', N'89.0000', N'93.5000', N'-4.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'232689', N'9074', N'202408150012', N'XYJ-1124135FPA', N'0180100879', N'DH1060H5
DES01373907/A.003', N'通风口装饰板', N'2024080274086', N'M240175', N'工程模', N'4', N'1', N'D+50', N'185', N'客户', N'6.0000', N'4.4000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233181', N'9075', N'202408240006', N'1410753', N'1410753', N'RSAG8.038.52850 ', N'金属支架', N'邮件招标', N'M240176', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'6.2000', N'6.3000', N'-0.1000', N'1.5300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233472', N'9076', N'202408300031', N'北美818', N'2405418', N'B04091410', N'压缩机后罩', N'关于北美818压机后罩新开模具免招标', N'M240177', N'工程模', N'5', N'1', N'D+25', N'100', N'客户', N'20.0000', N'18.6000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233640', N'9077', N'202409020092', N'JC61-03783A', N'JC61-03783A', N'BRACKET PR L', N'JC61-03783A', N'邮件', N'M240189', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.9000', N'0.5800', N'0.3200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233640', N'9078', N'202409020093', N'JC61-03784A', N'JC61-03784A', N'BRACKET-PR_R', N'JC61-03784A', N'邮件', N'M240190', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.8000', N'0.5100', N'0.2900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233640', N'9079', N'202409020099', N'JC61-08567A', N'JC61-08567A', N'FRAME-LEET', N'JC61-08567A', N'邮件', N'M240191', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'2.9684', N'1.6420', N'1.3264', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233640', N'9080', N'202409020100', N'JC61-00931A', N'JC61-00931A', N'BRACKET-P-PULLEY', N'JC61-00931A', N'邮件', N'M240192', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.4685', N'0.3000', N'0.1685', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233646', N'9081', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233646', N'9082', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233640', N'9085', N'202409030011', N'5B22-40555', N'5B227-40555', N'BRACKET SUPPORT-ISA', N'5B227-40555  ', N'邮件', N'M240193', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.9000', N'0.6270', N'0.2730', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233724', N'9086', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9087', N'202409040013', N'日本热泵洗烘一体机', N'2423547
2423548', N'X04010602
X04010603', N'左上加强件右上加强件', N'日本热泵洗烘一体机左上、右上加强件新开模招标', N'M240178', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'16.0000', N'13.3000', N'2.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9088', N'202409040014', N'日本热泵洗烘一体机', N'2423551', N'X04010604', N'左下加强件', N'日本热泵洗烘一体机左下、右下、前上加强件新开模招标', N'M240179', N'工程模', N'3', N'1', N'D+25', N'100', N'客户', N'9.8000', N'9.9000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9089', N'202409040015', N'日本热泵洗烘一体机', N'2423552', N'X04010605', N'右下加强件', N'日本热泵洗烘一体机左下、右下、前上加强件新开模招标', N'M240180', N'工程模', N'3', N'1', N'D+25', N'100', N'客户', N'8.1000', N'8.4000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9090', N'202409040016', N'日本热泵洗烘一体机', N'2423555', N'X04010607', N'前上加强件', N'日本热泵洗烘一体机左下、右下、前上加强件新开模招标', N'M240181', N'工程模', N'5', N'1', N'D+25', N'100', N'客户', N'16.1000', N'16.3000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9091', N'202409040017', N'日本热泵洗烘一体机', N'2423554', N'X04010606', N'前中加强件', N'日本热泵洗烘一体机运输、前中加强件新开模招标', N'M240182', N'工程模', N'3', N'1', N'D+25', N'100', N'客户', N'10.7000', N'11.5000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9092', N'202409040018', N'日本热泵洗烘一体机', N'2423559', N'X04010608', N'运输上加强件', N'日本热泵洗烘一体机运输、前中加强件新开模招标', N'M240183', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'15.1000', N'15.9000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9093', N'202409040019', N'日本热泵洗烘一体机', N'2423562', N'X04010609', N'运输加强件下', N'日本热泵洗烘一体机运输、前中加强件新开模招标', N'M240184', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'15.2000', N'16.1000', N'-0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9094', N'202409040020', N'日本热泵洗烘一体机', N'2423599', N'X04010610', N'风扇支架', N'日本热泵洗烘一体机后盖板、支架新开模招标', N'M240185', N'工程模', N'2', N'1', N'D+25', N'100', N'客户', N'2.5000', N'2.1000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9095', N'202409040021', N'日本热泵洗烘一体机', N'2428577', N'X04020413', N'后盖板', N'日本热泵洗烘一体机后盖板、支架新开模招标', N'M240186', N'工程模', N'2', N'1', N'D+25', N'100', N'客户', N'9.6000', N'8.3000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9096', N'202409040022', N'日本热泵洗烘一体机', N'2427081', N'X04030722', N'底脚安装板', N'日本热泵洗烘一体机后盖板、支架新开模招标', N'M240187', N'工程模', N'1', N'1', N'D+25', N'100', N'客户', N'2.9000', N'2.5000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233743', N'9097', N'202409040023', N'日本热泵洗烘一体机', N'2426791', N'X04030721', N'冷凝盘', N'日本热泵洗烘一体机冷凝盘新开模招标', N'M240188', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'24.0000', N'24.2000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233784', N'9098', N'202409050032', N'1409745', N'1409745
', N'RSAG8.038.52808', N'底座连接支架', N'询价', N'系统生成', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'13.1000', N'6.2900', N'6.8100', N'6.2900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233784', N'9099', N'202409050033', N'1409953', N'1409953
', N'RSAG8.038.52818', N'底座连接支架', N'询价', N'系统生成', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'15.2000', N'8.9000', N'6.3000', N'8.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233873', N'9100', N'202409060090', N'1409745', N'1409745', N'RSAG8.038.52808', N'底座连接支架', N'询价', N'M240194', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'13.1000', N'6.8000', N'6.3000', N'6.2900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'233873', N'9101', N'202409060091', N'1409953', N'1409953', N'RSAG8.038.52818', N'底座连接支架', N'询价', N'M240195', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'15.2000', N'8.3000', N'6.9000', N'8.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234000', N'9102', N'202409090046', N'电控盒', N'16421038000467', N'BJ24000540~542', N'电控盒', N'系统招标', N'M240196', N'工程模', N'6', N'1', N'D+27', N'300', N'客户', N'10.5000', N'7.9000', N'2.6000', NULL, N'P1-P3 新开P4-P6 改模样件数量不低于300件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234250', N'9103', NULL, N'套环工装', N'套环工装', N'φ9.52-25 ', N'套环工装', N'邮件', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'0.2000', N'0.1800', N'0.0200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234289', N'9104', N'202409140001', N'门壳', N'0120104017', N'DES01371702/A.001
CH 3E7F0S', N'门壳', N'2024082974434', N'M240197', N'工程模', N'4', N'1', N'D+50', N'30', N'客户', N'36.0000', N'26.8000', N'9.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234311', N'9105', N'202409140034', N'09D电控盒', N'11321012000039', N'BJ24000548~552', N'09D电控盒防护盖(变频)', N'系统', N'M240198', N'工程模', N'5', N'1', N'D+45', N'500', N'客户', N'11.6000', N'9.3000', N'2.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234311', N'9106', N'202409140035', N'09D电控盒', N'11321012000040', N'BJ24000553~557', N'09D电控盒防护座(变频)', N'系统', N'M240199', N'工程模', N'5', N'1', N'D+45', N'500', N'客户', N'13.1500', N'10.5000', N'2.6500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234475', N'9107', N'202409180088', N'1411583', N'1411583', N'RSAG8.038.52947', N'金属支架', N'询价', N'M240200', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'2.7000', N'2.1000', N'0.6000', N'0.4500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234620', N'9108', N'202409200024', N'801020051900', N'801020051900', N'后端盖', N'XD-180ALH后端板', N'邮件', N'M240201', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'33.5000', N'-33.5000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234620', N'9109', N'202409200025', N'0170100681', N'0170100681', N'前端盖', N'XD-150AL1-7前端板', N'邮件', N'M240202', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'28.9000', N'-28.9000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234620', N'9110', N'202409200026', N'0170100762', N'0170100762', N'前端盖', N'KFD-35T镀锌板前端板', N'邮件', N'M240203', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'26.7000', N'-26.7000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234620', N'9111', N'202409200027', N'0170100764', N'0170100764', N'前端盖', N'KFD-35Y1镀锌板前端板', N'邮件', N'M240204', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'27.4000', N'-27.4000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234642', N'9112', N'202409200038', N'2433664', N'2433664', N'KJW0100196', N'端板', N'平度工厂W2X钣金B类模具招标后议价申请', N'M240205', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'4.5000', N'4.1000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234642', N'9113', N'202409200039', N'2433667', N'2433667', N'KJW0100194', N'端板-大', N'平度工厂W2X钣金B类模具招标后议价申请', N'M240206', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'10.0000', N'8.9000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234642', N'9114', N'202409200040', N'2433462', N'2433462', N'KJW0000691', N'连接板', N'平度工厂W2X钣金B类模具招标后议价申请', N'M240207', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'6.9000', N'5.9000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234642', N'9115', N'202409200041', N'2433463', N'2433463', N'KJW0000692', N'阀板', N'平度工厂W2X钣金B类模具招标后议价申请', N'M240208', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'7.5000', N'6.8000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234776', N'9116', N'202409230045', N'2434473', N'2434473', N'L04052122', N'左侧加强板', N'关于立柜800新开钣金模具- -招标2组', N'M240209', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'4.5000', N'4.6000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234776', N'9117', N'202409230046', N'2434469', N'2434469', N'L04052124', N'右侧加强板', N'关于立柜800新开钣金模具- -招标2组', N'M240210', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'4.5000', N'4.7000', N'-0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234776', N'9118', N'202409230047', N'2434493', N'2434493', N'L04040565', N'箱底板', N'关于立柜800新开钣金模具- -招标2组', N'M240211', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'18.0000', N'18.4000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234813', N'9119', N'202409240031', N'美式24寸干衣机', N'2430992', N'X04030730', N'顶盖板', N'美式24寸干衣机顶盖板和前板铰链加强件新开模招标', N'M240212', N'工程模', N'5', N'1', N'D+25', N'100', N'待定', N'19.5000', N'21.1000', N'-1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234813', N'9120', N'202409240032', N'美式24寸干衣机', N'2430996', N'X04030731', N'前板铰链加强件', N'美式24寸干衣机顶盖板和前板铰链加强件新开模招标', N'M240213', N'连续模', N'1', N'1', N'D+25', N'100', N'待定', N'3.5000', N'3.8000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234814', N'9121', N'202409240035', N'1576679', N'1576679', N'X04030005', N'内筒后盖', N'邮件【中标通知】1912332前法兰、1576679后法兰新开模招标', N'M240214', N'工程模', N'2', N'1', N'D+25', N'100', N'待定', N'30.0000', N'25.5000', N'4.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234814', N'9122', N'202409240036', N'1912332', N'1912332', N'X04030184', N'内筒前盖', N'邮件【中标通知】1912332前法兰、1576679后法兰新开模招标', N'M240215', N'工程模', N'1', N'1', N'D+25', N'100', N'待定', N'15.0000', N'11.9000', N'3.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'234995', N'9123', N'202409270190', N'MWH619B', N'MWH619B', N'金属支架', N'金属支架', N'邮件招标', N'M240216', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'1.5000', N'1.1000', N'0.4000', N'0.4000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235023', N'9124', N'202409280004', N'2426847', N'2426847', N'X04020412', N'后盖板', N'60L直驱项目后盖板新开模招标', N'M240217', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'17.8000', N'17.2000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235090', N'9125', N'202409290005', N'0170100763', N'0170100763', N'KFD-35Y1', N'后端盖', N'邮件招标', N'M240218', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'31.2000', N'-31.2000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235090', N'9126', N'202409290006', N'0170100765', N'0170100765', N'KFD-35T ', N'后端盖', N'邮件招标', N'M240219', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'31.2000', N'-31.2000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235134', N'9127', N'202409300012', N'XYJ-1124154', N'0020104927', N'
DES01419205/A.001
BR26SSB5-S', N'外壳后U型+后背盖板1', N'2024091975109', N'M240220', N'工程模', N'5', N'1', N'D+60', N'50', N'客户', N'81.0000', N'90.8000', N'-9.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235322', N'9128', N'202410070004', N'XYJ-1124156', N'0020104936', N'DES01412739/A.002
GD27SSB5-S', N'前板', N'2024091975110', N'M240221', N'工程模', N'5', N'1', N'D+60', N'85', N'客户', N'64.0000', N'64.1000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235329', N'9129', N'202410070018', N'1411659', N'1411659', N'RSAG8.038.52963', N'金属支架', N'XBJ20240924003', N'M240222', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'5.0000', N'3.7000', N'1.3000', N'2.1100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9130', N'202410100032', N'1324479', N'1324479', N'RSAG8.038.10030', N'金属支架', N'询报价', N'M240223', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.6000', N'1.9000', N'2.7000', N'0.8600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9131', N'202410100033', N'1324480', N'1324480', N'RSAG8.038.10031', N'金属支架', N'询报价', N'M240224', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'6.3000', N'2.1000', N'4.2000', N'2.5100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9132', N'202410100034', N'1324481', N'1324481', N'RSAG8.038.10032', N'金属支架', N'询报价', N'M240225', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'3.7500', N'2.2000', N'1.5500', N'3.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9133', N'202410100035', N'1324482', N'1324482', N'RSAG8.038.10033', N'金属支架', N'询报价', N'M240226', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.1500', N'1.7000', N'2.4500', N'0.7900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9134', N'202410100036', N'1324483', N'1324483', N'RSAG8.038.10034', N'金属支架', N'询报价', N'M240227', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'3.9000', N'1.7000', N'2.2000', N'1.6100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9135', N'202410100037', N'1324484', N'1324484', N'RSAG8.038.10035', N'金属支架', N'询报价', N'M240228', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'3.6000', N'2.7000', N'0.9000', N'1.8000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9136', N'202410100038', N'1324486', N'1324486', N'RSAG8.038.10037', N'金属支架', N'询报价', N'M240229', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'3.2500', N'1.8000', N'1.4500', N'1.4000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235593', N'9137', N'202410100039', N'1324493', N'1324493', N'RSAG8.038.10038', N'金属支架', N'询报价', N'M240230', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.2000', N'2.3000', N'1.9000', N'1.5100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235665', N'9138', N'202410110032', N'JC61-04476A', N'JC61-04476A
', N'新制模版', N'新制 模版', N'邮件', N'L240013', N'连续模', N'1', N'1', N'D+12', N'0', N'新兴', N'1.1000', N'0.9266', N'0.1734', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235665', N'9139', N'202410110033', N'JC61-04980A', N'JC61-04980A', N'新制模版', N'新制 模版', N'邮件', N'L240014', N'连续模', N'1', N'1', N'D+12', N'0', N'新兴', N'1.1000', N'0.9718', N'0.1282', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235862', N'9140', N'202410150026', N'3P天花Y 阀板（美标)', N'16421014000187', N'3P天花Y 阀板（美标)', N'3P天花Y 阀板（美标)', N'空调24年非材-美洲固定拖天花内机24k项目 ', N'M240231', N'工程模', N'4', N'1', N'D+45', N'500', N'客户', N'6.7000', N'5.9000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235862', N'9141', N'202410150027', N'5P天花Q 蒸发器挂耳三排φ7', N'16421125000010', N'5P天花Q 蒸发器挂耳三排φ7', N'5P天花Q 蒸发器挂耳三排φ7', N'空调24年非材-美洲固定拖天花内机24k项目 ', N'M240232', N'工程模', N'4', N'1', N'D+45', N'500', N'客户', N'7.2000', N'6.2000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'235863', N'9142', N'202410150024', N'GAMORA', N'5B227-00010', N'BRACKET DRIVE-FEED', N'5B227-00010', N'邮寄', N'M240233', N'工程模', N'2', N'1', N'D+25', N'0', N'客户', N'0.9898', N'0.6900', N'0.2998', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236067', N'9143', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236197', N'9144', N'202410190010', N'法兰盘', N'0030104025', N'DES01214942/A.001
XQB100-BZ23D', N'法兰盘', N'2024101175402', N'M240234', N'工程模', N'3', N'1', N'D+55', N'300', N'客户', N'13.0000', N'7.2000', N'5.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236197', N'9145', N'202410190011', N'内桶料片', N'0030104026', N'DES01448336/A.001
XQB100-BZ23D', N'内桶料片', N'2024101175402', N'M240235', N'工程模', N'2', N'1', N'D+55', N'185', N'客户', N'30.0000', N'21.0000', N'9.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236256', N'9146', N'202410210014', N'箱体', N'0030101566', N'DES01451104/A
500-通用', N'箱体', N'2024101575418', N'M240236', N'工程模', N'2', N'1', N'D+60', N'30', N'客户', N'46.0000', N'36.2000', N'9.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236393', N'9147', NULL, NULL, NULL, NULL, NULL, N'出口大直径项目加强件改模招标
当前为第2轮报价，投标截止时间：2024-10-22 16:10:00', N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236393', N'9148', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236562', N'9149', N'202410250012', N'110L干衣机项目', N'2439359', N'X04010620', N'侧板', N'110L干衣机项目侧板新开模招标', N'M240237', N'工程模', N'4', N'1', N'D+25', N'100', N'待定', N'31.0000', N'37.2000', N'-6.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236728', N'9150', N'202410280028', N'1325379', N'1325379', N'lss_cover光源盖板', N'光源盖板', N'询价', N'M240238', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.0000', N'2.5000', N'1.5000', N'1.9700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236728', N'9151', N'202410280029', N'1325380', N'1325380', N'ILL_COVER照明主盖板', N'照明主盖板', N'询价', N'M240239', N'工程模', N'3', N'1', N'D+25', N'10', N'瑞利杰', N'4.0000', N'2.3000', N'1.7000', N'3.7700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'236728', N'9152', N'202410280030', N'1325381', N'1325381', N'eye_stents_bracket复眼支架', N'复眼支架', N'询价', N'M240240', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.0000', N'1.9000', N'2.1000', N'0.5700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237032', N'9153', N'202411010005', N'XYJGZ-1124208', N'0030102826', N'MJBG061267 
DES00574091/B
OB580老平台经济型', N'内桶料片', N'MJBG061267 ', N'M240241', N'工程模', N'2', N'1', N'D+50', N'0', N'客户', N'25.4000', N'23.4000', N'2.0000', NULL, N'“0”代表待定客户提供一套旧模具改制新模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9154', N'202411020009', N'1325623', N'1325623', N'照明主盖板', N'照明主盖板', N'询价', N'M240242', N'工程模', N'3', N'1', N'D+25', N'20', N'瑞利杰', N'5.7000', N'2.7000', N'3.0000', N'5.2500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9155', N'202411020010', N'1325624', N'1325624', N'光源主盖板', N'光源主盖板', N'询价', N'M240243', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'2.2000', N'0.9000', N'1.3000', N'0.8200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9156', N'202411020011', N'1325625', N'1325625', N'扩散轮盖板', N'扩散轮盖板', N'询价', N'M240244', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'3.1000', N'1.4000', N'1.7000', N'0.8500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9157', N'202411020012', N'1325627', N'1325627', N'光源反射镜压合弹片（左）', N'光源反射镜压合弹片（左）', N'询价', N'M240245', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'5.8000', N'2.4000', N'3.4000', N'0.8900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9158', N'202411020013', N'1325628', N'1325628', N'光源反射镜压合弹片（右）', N'光源反射镜压合弹片（右）', N'询价', N'M240246', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'5.8000', N'2.4000', N'3.4000', N'1.0100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9159', N'202411020014', N'1325629', N'1325629', N'C1固定弹片', N'C1固定弹片', N'询价', N'M240247', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'5.2000', N'2.0000', N'3.2000', N'0.9300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9160', N'202411020015', N'1325630', N'1325630', N'扩散轮固定支架', N'扩散轮固定支架', N'询价', N'M240248', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'5.5000', N'2.1000', N'3.4000', N'0.6000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9161', N'202411020016', N'1325631', N'1325631', N'复眼弹片', N'复眼弹片', N'询价', N'M240249', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'5.3000', N'2.0000', N'3.3000', N'0.9900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9162', N'202411020017', N'1325632', N'1325632', N'玻片支架', N'玻片支架', N'询价', N'M240250', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'6.3000', N'2.6000', N'3.7000', N'0.9600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9163', N'202411020018', N'1325634', N'1325634', N'TIR弹片（左）', N'TIR弹片（左）', N'询价', N'M240251', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'5.8000', N'2.4000', N'3.4000', N'1.0100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237125', N'9164', N'202411020019', N'1325635', N'1325635', N'TIR弹片（右）', N'TIR弹片（右）', N'询价', N'M240252', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'6.0000', N'2.4000', N'3.6000', N'1.0100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237143', N'9165', N'202411020030', N'BCD-509W', N'2440870', N'F1导轨左支架', N'F1导轨左支架', N'天池双系统BCD-509W导轨钣金件4套项目信息', N'M240253', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'11.8000', N'9.9000', N'1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237143', N'9166', N'202411020031', N'BCD-509W', N'2440871', N'F1导轨右支架', N'F1导轨右支架', N'天池双系统BCD-509W导轨钣金件4套项目信息', N'M240254', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'11.9000', N'9.9000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237143', N'9167', N'202411020032', N'BCD-509W', N'2440872', N'F2导轨左支架', N'F2导轨左支架', N'天池双系统BCD-509W导轨钣金件4套项目信息', N'M240255', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'12.1000', N'10.1000', N'2.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'237143', N'9168', N'202411020033', N'BCD-509W', N'2440873', N'F2导轨右支架', N'F2导轨右支架', N'天池双系统BCD-509W导轨钣金件4套项目信息', N'M240256', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'12.2000', N'10.1000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238616', N'9169', N'202411110040', N'XYJ-1124181', N'0180100886', N'DES01384643/A.001
HD70-A2979U1（独联体）', N'前板', N'2024102975845', N'M240257', N'工程模', N'5', N'1', N'D+50', N'94', N'客户', N'72.0000', N'68.1000', N'3.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238713', N'9170', N'202411120024', N'XYJ-1124192', N'0030104045', N'DES01491224/A.001
XQB100-BZ23D', N'内桶料片', N'2024110776171', N'M240258', N'工程模', N'2', N'1', N'D+45', N'185', N'客户', N'29.9900', N'21.4000', N'8.5900', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238756', N'9171', N'202411130019', N'1405832', N'1405832', N'底座连接支架RSAG8.038.51428-01\ROH', N'底座连接支架RSAG8.038.51428-01\ROH', N'底座连接支架RSAG8.038.51428-01\ROH', N'M240264', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'16.2000', NULL, N'16.2000', NULL, N'复制模具25年2月份开始分摊模具费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238756', N'9172', N'202411130020', N'1303727', N'1303727', N'RSAG8.038.9291-02', N'RSAG8.038.9291-02', N'RSAG8.038.9291-02', N'M240265', N'工程模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'9.9000', NULL, N'9.9000', NULL, N'复制模具外协已开模具24年12月份开始分摊模具费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238756', N'9173', N'202411130021', N'1313469', N'1313469', N'底座连接支架\RSAG8.038.9680-01\ROH
', N'底座连接支架\RSAG8.038.9680-01\ROH', N'底座连接支架\RSAG8.038.9680-01\ROH', N'M240266', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'10.8000', NULL, N'10.8000', NULL, N'复制模具外协已开模具24年12月份开始分摊模具费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238757', N'9174', N'202411130022', N'0020105040', N'0020105040', N'DES01493552/A.001', N'过滤器门盖', N'2024110976229', N'M240259', N'工程模', N'3', N'1', N'D+35', N'150', N'客户', N'5.0000', N'3.1000', N'1.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238757', N'9175', N'202411130023', N'0020105026', N'0020105026', N'DES01476609/A.001', N'前板1', N'2024110976229', N'M240260', N'工程模', N'7', N'1', N'D+35', N'150', N'客户', N'110.0000', N'93.4000', N'16.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238757', N'9176', N'202411130025', N'00201050270020105028', N'0020105027
0020105028', N'DES01476628/A.001
DES01476627/A.001', N'外壳左侧板+外壳右侧板1 2', N'2024110976229', N'M240261', N'工程模', N'3', N'1', N'D+35', N'150', N'客户', N'102.0000', N'112.0000', N'-10.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238757', N'9177', N'202411130026', N'0020105032', N'0020105032', N'DES01493545/A.001', N'铁台面板', N'2024110976229', N'M240262', N'工程模', N'6', N'1', N'D+35', N'150', N'客户', N'83.0000', N'73.5000', N'9.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'238757', N'9178', N'202411130027', N'0020105025', N'0020105025', N'DES01490694/A.001', N'前板', N'2024110976229', N'M240263', N'工程模', N'7', N'1', N'D+35', N'150', N'客户', N'110.0000', N'94.1000', N'15.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239091', N'9179', N'202411190018', N'XYJ-1124199', N'0030104047', N'DES01493579/A.001
XQB120-BS57A', N'内桶料片', N'2024111176313', N'M240267', N'工程模', N'2', N'1', N'D+50', N'333', N'客户', N'32.0000', N'25.7000', N'6.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239091', N'9180', N'202411190019', N'XYJ-1124199', N'0030104037', N'DES01474884/A.001
XQB120-BS53D', N'法兰盘', N'2024111176234', N'M240268', N'工程模', N'3', N'1', N'D+45', N'403', N'客户', N'14.5000', N'9.5000', N'5.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239111', N'9181', N'202411180024', N'2024-JLBTQW-W3010', N'KN80', N'KN80', N'中型带式水路运输捆绑加固器材', N'邮件', N'L240015', N'连续模', N'1', N'1', N'2024/12/3', N'0', N'客户', N'69.9600', N'69.9600', N'0.0000', NULL, N'（600件*单价=总价）')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239237', N'9182', N'202411210025', N'XYJ-1124201', N'0020105038
0020105039', N'外壳左右侧板', N'外壳左右侧板', N'2024111976626', N'M240269', N'工程模', N'3', N'1', N'D+35', N'150', N'客户', N'82.2000', N'70.5000', N'11.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239237', N'9183', N'202411210026', N'XYJ-1124201', N'0020105020', N'前板', N'前板', N'2024111976626', N'M240270', N'工程模', N'7', N'1', N'D+35', N'150', N'客户', N'151.0000', N'123.2000', N'27.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239333', N'9184', N'202411220029', N'XYJ-1124202', N'0020104803', N'DES01499455/A
彩板箱体', N'外壳后U型', N'2024111576416', N'M240271', N'工程模', N'5', N'1', N'D+50', N'30', N'客户', N'123.0000', N'97.6000', N'25.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239333', N'9185', N'202411220030', N'XYJ-1124202', N'0020104805', N'DES01501044/A
G100368HBD14LSU1', N'后背盖板', N'2024111576482', N'M240272', N'连续模', N'1', N'1', N'D+50', N'30', N'客户', N'3.3000', N'3.0000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239368', N'9186', N'202411220053', N'XWJ-1124029', N'0120104069', N'DES01335891/A.006
XS1B2TB8LCFB', N'内胆底部 ', N'2024111276222', N'M240273', N'工程模', N'4', N'1', N'D+55', N'300', N'客户', N'65.0000', N'65.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239368', N'9187', N'202411220054', N'XWJ-1124027', N'0120104067', N'DES01197180/A.012
XS1B2TB8LCFB', N'内胆中部', N'2', N'M240274', N'工程模', N'3', N'1', N'D+55', N'300', N'客户', N'80.0000', N'80.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239405', N'9188', N'202411220082', N'无锡滚筒内筒前后盖复制模MZB2411130017', N'12238100009083', N'MD100T15-3010422', N'内筒后盖', N'MBJ2411180068', N'M240276', N'工程模', N'2', N'1', N'D+45', N'0', N'客户', N'25.3000', N'21.9000', N'3.4000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239405', N'9189', N'202411220083', N'无锡滚筒内筒前后盖复制模MZB2411130017', N'12238100008382', N'TD100MS9ILZ-301032', N'内筒前盖', N'MBJ2411180068', N'M240277', N'工程模', N'4', N'1', N'D+45', N'0', N'客户', N'31.7000', N'27.3000', N'4.4000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239405', N'9190', N'202411220084', N'无锡滚筒内筒前后盖复制模MZB2411130017', N'P0000003274710
12238100008552
12238100000103
12238', N'MFE70-U1208_C31E-EN_E-301042
TD100-1618WMIDG-30104', N'内筒后盖', N'MBJ2411180068', N'M240278', N'连续模', N'1', N'1', N'D+45', N'0', N'客户', N'28.0000', N'24.2000', N'3.8000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239496', N'9191', N'202411250053', N'立柜700', N'2443086', N'安装板(商柜)', N'L04112604IMJ6370020034D2411000001-001', N'关于立柜700新开安装板模具招标', N'M240275', N'工程模', N'2', N'1', N'D+25', N'100', N'客户', N'3.7000', N'2.7000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239722', N'9192', N'202411270088', N'XYJ-1124213', N'0020105105', N'DES01491169/A.002
CEB12SWDUTWGU1', N'前板', N'2024112076671', N'M240279', N'工程模', N'7', N'1', N'D+45', N'50', N'客户', N'99.0000', N'97.8000', N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239835', N'9193', N'202411280207', N'1915255', N'1915255', N'法兰\三筒/3mm\X04030219\镀锌板\无处理', N'小法兰', N'微信通知', N'M240280', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', NULL, N'此模具免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239998', N'9194', N'202411300016', N'渤海法式', N'2446749', N'B04061481', N'隔板梁', N'关于渤海法式新开钣金模具招标-3组', N'M240281', N'工程模', N'3', N'1', N'D+25', N'100', N'待定', N'8.5000', N'8.5000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'239998', N'9195', N'202411300017', N'渤海法式', N'2444541', N'B04051483', N'加强铁', N'关于渤海法式新开钣金模具招标-3组', N'M240282', N'工程模', N'2', N'1', N'D+25', N'100', N'待定', N'5.7000', N'5.7000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240011', N'9196', N'202411300057', N'XYJ-1124221', N'0180100904', N'DES01488643/A.001
GA100-STQ75JU1', N'前板 ', N'2024111276329', N'M240283', N'工程模', N'5', N'1', N'D+45', N'30', N'客户', N'76.0000', N'72.0000', N'4.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240053', N'9197', N'202411300113', N'XYJ-1124219', N'0020104692', N'DES01517870/A
GD 27SB5-S', N'前板', N'2024112276766', N'M240284', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'73.4000', N'73.4000', N'0.0000', NULL, N'成本未评估')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240056', N'9198', N'202411300114', N'XYJ-1124222', N'0020105109', N'DES01490746/A.001
XQG100-PBLEG78A7U1', N'前板', N'2024112576884', N'M240285', N'工程模', N'5', N'1', N'D+55', N'100', N'客户', N'75.0000', N'75.0000', N'0.0000', NULL, N'成本未评估')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240182', N'9199', N'202412020182', N'XYJ-1124223', N'0020105083', N'DES01452493/A.001
CE AB13SWNTLXU1', N'外壳后U型', N'2024112376724', N'M240286', N'工程模', N'5', N'1', N'D+55', N'250', N'客户', N'105.0000', N'105.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240182', N'9200', N'202412020183', N'XYJ-1124224', N'0020105096', N'DES01518405/A.002
CE AB13SWNTLXU1', N'前板', N'2024112376724', N'M240287', N'工程模', N'6', N'1', N'D+55', N'190', N'客户', N'111.6000', N'111.6000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240228', N'9201', N'202412020238', N'XYJ-1124228', N'0030104061', N'DES01517147/A.001
XQB120-BZ53D', N'法兰盘', N'2024112576863', N'M240288', N'工程模', N'3', N'1', N'D+50', N'140', N'客户', N'15.7000', N'15.7000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240316', N'9202', N'202412030098', N'XYJ-1124229', N'0030104035', N'DES01493578/A.001
XQB120-BZ53D', N'内桶料片', N'2024112576863/76828', N'M240289', N'工程模', N'2', N'1', N'D+50', N'120', N'客户', N'31.8500', N'31.8500', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'240434', N'9203', N'202412040048', N'55E3A', N'1214995', N'金属支架\RSAG8.038.7278\中性\ROH', N'金属支架', N'微信通知', N'M240290', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'2.7000', N'0.0000', N'2.7000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241645', N'9204', N'202412060019', N'冷柜创新平台144', N'2453354', N'L04090730
IMJ6370020020D2411000007-002', N'压缩机支撑板', N'关于冷柜创新平台144新开钣金模具招标', N'M240293', N'工程模', N'4', N'1', N'D+25', N'100', N'待定', N'16.0000', N'13.0000', N'3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241670', N'9205', N'202412060021', N'XYJ-1124236', N'0020105100', N'DES01498645/A.001
CE AB13SWNTLXU1', N'铁台面板', N'2024112376724', N'M240291', N'工程模', N'5', N'1', N'D+60', N'190', N'客户', N'85.0000', N'85.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241670', N'9206', N'202412060016', N'XYJ-1124235', N'0180100908', N'DES01520821/A.001
CG S12BYTUTWGU1', N'前板', N'2024113077184', N'M240292', N'工程模', N'7', N'1', N'D+45', N'75', N'客户', N'105.0000', N'102.8000', N'2.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241769', N'9207', N'202412070056', N'创新平台297', N'2453289', N'L04052162', N'底部加强铁(BD297)', N'冷柜创新平台297新开钣金模具招标', N'M240294', N'工程模', N'2', N'1', N'D+25', N'100', N'待定', N'4.9000', N'3.7000', N'1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9208', N'202412090036', N' 100L9Q ', N'1325224', N'金属支架\RSAG8.038.10058 ', N'金属支架', N'XBJ20241203022', N'M240295', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'11.2000', N'5.5000', N'5.7000', N'6.2800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9209', N'202412090037', N' 100L9Q ', N'1325225', N'金属支架 RSAG8.038.10059', N'金属支架', N'XBJ20241203022', N'M240296', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'8.5000', N'4.6000', N'3.9000', N'4.0700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9210', N'202412090038', N' 100L9Q ', N'1325226', N'金属支架\RSAG8.038.10060', N'金属支架', N'XBJ20241203022', N'M240297', N'工程模', N'3', N'1', N'D+25', N'10', N'瑞利杰', N'5.2000', N'2.8000', N'2.4000', N'2.9100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9211', N'202412090039', N' 100L9Q ', N'1325227', N'金属支架 RSAG8.038.10061', N'金属支架', N'XBJ20241203022', N'M240298', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'6.1000', N'3.1000', N'3.0000', N'0.9900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9212', N'202412090040', N' 100L9Q ', N'1325228 ', N'金属支架\RSAG8.038.10062', N'金属支架', N'XBJ20241203022', N'M240299', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'6.0000', N'3.2000', N'2.8000', N'3.0800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9213', N'202412090041', N' 100L9Q ', N'1325229', N'金属支架 \RSAG8.038.10063', N'金属支架', N'XBJ20241203022', N'M240300', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'15.0000', N'7.2000', N'7.8000', N'7.3200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9214', N'202412090042', N' 100L9Q ', N'1325230 ', N'金属支架\RSAG8.038.10064 ', N'金属支架', N'XBJ20241203022', N'M240301', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'0.0000', N'0.9000', N'-0.9000', N'10.0800', N'P1 P2 P3 与1325229共模此模具免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9215', N'202412090043', N' 100L9Q ', N'1325231', N'金属支架\RSAG8.038.10065', N'金属支架', N'XBJ20241203022', N'M240302', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'5.0000', N'3.9000', N'1.1000', N'5.2800', N'P2 P3 与1325229 共模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9216', N'202412090044', N' 100L9Q ', N'1326429', N'RSAG8.038.10165', N'金属支架', N'XBJ20241203022', N'M240303', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'6.1000', N'3.0000', N'3.1000', N'5.5200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241889', N'9217', N'202412090045', N'VL7R', N'1326176', N'照明主盖板', N'金属支架', N'XBJ20241203023', N'M240304', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'4.0000', N'1.6000', N'2.4000', N'3.7700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'241953', N'9218', N'202412100041', N'XYJ-1124241', N'0030103679', N'DES01490677/A
MS80-BZ286U1', N'箱体', N'2024111676163', N'M240305', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'44.0000', N'44.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242071', N'9219', N'202412110017', N'XYJ-1124242', N'0020105153', N'DES01527259/A.002
CZ B12SWNVS12YTTLCU1', N'前板', N'2024120377247', N'M240306', N'工程模', N'7', N'1', N'D+70', N'100', N'客户', N'185.0000', N'183.6000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242180', N'9220', N'202412120066', N'XYJ-1124243', N'0020105165', N'DES01537623/A.001
CE B13SWVCURSEU1', N'前板', N'2024120777391', N'M240307', N'工程模', N'6', N'1', N'D+70', N'80', N'客户', N'106.0000', N'97.9000', N'8.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242464', N'9221', N'202412160109', N'1414173', N'1414173', N'底座连接支架RSAG8.038.53472', N'底座连接支架', N'XBJ20241212017', N'M240308', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'12.2000', N'9.2000', N'3.0000', N'0.9800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242464', N'9222', N'202412160110', N'1413682', N'1413682', N'底座连接支架RSAG8.038.53439', N'底座连接支架', N'XBJ20241212017', N'M240309', N'工程模', N'5', N'1', N'D+25', N'20', N'瑞利杰', N'9.5000', N'6.7000', N'2.8000', N'10.5500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242923', N'9223', N'202412200067', N'XYJ-1124252', N'0020104803', N'DES01543205/A
彩板箱体', N'外壳后U型+后背盖板', N'2024121277651', N'M240310', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'123.0000', N'97.6000', N'25.4000', NULL, N'天津备份模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242923', N'9224', N'202412200068', N'XYJ-1124252', N'0020104805', N'DES01543203/A
G100368HBD14LSU1', N'后背盖板', N'2024121277651', N'M240311', N'连续模', N'1', N'1', N'D+55', N'30', N'客户', N'3.3000', N'3.0000', N'0.3000', NULL, N'天津备份模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242925', N'9225', N'202412200070', N'XYJ-1124251', N'0020104803', N'DES01543190/A
彩板箱体', N'外壳后U型+后背盖板', N'2024121277650', N'M240312', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'123.0000', N'97.6000', N'25.4000', NULL, N'黄岛备份')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242925', N'9226', N'202412200071', N'XYJ-1124251', N'0020104805', N'DES01543187/A
XQG100-BSENG87BBU1', N'后背盖板', N'2024121277650', N'M240313', N'连续模', N'1', N'1', N'D+55', N'30', N'客户', N'3.3000', N'3.0000', N'0.3000', NULL, N'黄岛备份')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'242972', N'9227', N'202412200117', N'XYJ-1124258', N'0180100906', N'DES01522434/A.002
CGY 10FL1U1', N'前板', N'2024121077481', N'M240314', N'工程模', N'5', N'1', N'D+70', N'50', N'客户', N'75.0000', N'68.3000', N'6.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243063', N'9228', N'202412210091', N'XYJ-1124259', N'0020104993', N'DES01444274/A.001
HW180-BPD14387GNU1 马来西亚', N'内筒前法兰', N'2024120577307', N'M240315', N'工程模', N'4', N'1', N'D+60', N'100', N'客户', N'37.0000', N'31.8000', N'5.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243063', N'9229', N'202412210092', N'XYJ-1124259', N'0020104994', N'DES01526252/A.003
HW180-BPD14387GNU1 马来西亚', N'前板', N'2024120377212', N'M240316', N'工程模', N'5', N'1', N'D+60', N'100', N'客户', N'98.0000', N'74.3000', N'23.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243157', N'9230', N'202412200102', N'1413358', N'1413358', N'底座连接支架\RSAG8.038.53429-01\ROH', N'底座连接支架', N'XBJ20241217013', N'M240317', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'26.0000', N'18.4000', N'7.6000', N'2.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243425', N'9231', N'202412250047', N'XYJ-1124261', N'0180100954', N'DES01541862/A.002
CG S12BYTUTWGU1', N'搅拌叶', N'2024121477760', N'M240323', N'工程模', N'7', N'1', N'D+65', N'130', N'客户', N'38.9500', N'23.2000', N'15.7500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243425', N'9232', N'202412250048', N'XYJ-1124261', N'0180100914', N'DES01544850/A.002
CG S13BYTURSEU1', N'前板', N'2024121677807', N'M240324', N'工程模', N'6', N'1', N'D+65', N'65', N'客户', N'115.0000', N'100.4000', N'14.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243429', N'9233', N'202412250065', N'2408316', N'2408316', N'B04111564-002', N'主控板盒盖-通用', N'海河平嵌十字、法式项目新开5套钣金模具', N'M240318', N'工程模', N'5', N'1', N'2025/02/05到达成都', N'100', N'客户', N'13.5000', N'10.9000', N'2.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243429', N'9234', N'202412250066', N'2359047', N'2359047', N'B04071431', N'冷冻导轨加强铁', N'海河平嵌十字、法式项目新开5套钣金模具', N'M240319', N'工程模', N'2', N'1', N'2025/02/05到达成都', N'100', N'客户', N'3.6000', N'2.8000', N'0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243429', N'9235', N'202412250067', N'2115458', N'2115458', N'B01081682', N'前脚固定板 （天池底脚）', N'海河平嵌十字、法式项目新开5套钣金模具', N'M240320', N'工程模', N'4', N'1', N'2025/02/05到达成都', N'100', N'客户', N'7.6000', N'6.1000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243429', N'9236', N'202412250068', N'2149843', N'2149843', N'B04061390', N'隔板梁', N'海河平嵌十字、法式项目新开5套钣金模具', N'M240321', N'工程模', N'3', N'1', N'2025/02/05到达成都', N'100', N'客户', N'10.2000', N'8.1000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243429', N'9237', N'202412250069', N'2455639', N'2455639', N'B04051487', N'拉手加强铁', N'海河平嵌十字、法式项目新开5套钣金模具', N'M240322', N'工程模', N'2', N'1', N'2025/02/05到达成都', N'100', N'客户', N'5.1000', N'4.1000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243539', N'9238', N'202412250078', N'XYJ-1124262', N'0030101566', N'DES01543186/A
500-通用', N'箱体', N'2024121277649', N'M240325', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'45.0000', N'39.2000', N'5.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243812', N'9239', N'202412280002', N'XYJ-1124166MJL', N'0030101509', N'DES01414036/A.001
HWM45-10B孟加拉', N'箱体（展开图）', N'2024090274680', N'M240326', N'工程模', N'2', N'1', N'D+60', N'30', N'客户', N'46.0000', N'38.9000', N'7.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243812', N'9240', N'202412280003', N'XYJ-1124166MJL', N'0030102209', N'DES01412971/A.002
HWM45-10B孟加拉', N'内桶料片1', N'2024083174559', N'M240327', N'工程模', N'2', N'1', N'D+60', N'30', N'客户', N'30.4000', N'21.7000', N'8.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243812', N'9241', N'202412280004', N'XYJ-1124166MJL', N'0030103570', N'DES01412992/A.001
HWM45-10B孟加拉', N'内桶料片2', N'2024083174559', N'M240328', N'工程模', N'2', N'1', N'D+60', N'30', N'客户', N'30.4000', N'22.0000', N'8.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243820', N'9242', N'202412260083', N'MST 70068293 侧板 GP 108', N'MST 70068293 侧板 GP 108', N'MST 70068293 侧板 GP 108', N'侧板', N'4300014278', N'M240329', N'工程模', N'4', N'1', N'2025/05/26', N'620', N'客户', N'13.4285', N'8.7500', N'4.6785', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243820', N'9243', N'202412260084', N'MST 70071269 N.O EOLIZED DRUM 前法兰 GP', N'MST 70071269 N.O EOLIZED DRUM 前法兰 GP', N'MST 70071269 N.O EOLIZED DRUM 前法兰 GP', N'前法兰', N'4300014278', N'M240330', N'工程模', N'4', N'1', N'2025/05/26', N'620', N'客户', N'12.2857', N'8.1700', N'4.1157', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'243820', N'9244', N'202412260085', N'MST 70068324 N.O 后板 GP', N'MST 70068324 N.O 后板 GP
70071920', N'MST 70068324 N.O 后板 GP
70071920', N'后板', N'4300014278', N'M240331', N'工程模', N'4', N'1', N'2025/05/26', N'620', N'客户', N'13.0000', N'8.3800', N'4.6200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244065', N'9245', N'202412300008', N'H7B12445A/B', N'H7B12445A/B', N'电机支架', N'电机支架', N'内部联络单', N'M240335', N'工程模', N'2', N'1', N'D+15', N'0', N'瑞利杰', N'0.0000', N'6.0000', N'-6.0000', NULL, N'新制P7 P8')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244146', N'9246', N'202412300108', N'XYJ-1124271YN', N'0030104062', N'DES01542271/A.001
AWM10-B316L(B)', N'CABINET（箱体）', N'2024121277653', N'M240332', N'工程模', N'2', N'1', N'D+65', N'30', N'客户', N'47.0000', N'40.3000', N'6.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244146', N'9247', N'202412300109', N'XYJ-1124275YN', N'0020104687', N'DES01498851/A.001
AW12-BD4377LU1(B)', N'前板 ', N'2024111476391', N'M240333', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'77.0000', N'70.5000', N'6.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244146', N'9248', N'202412300110', N'XYJ-1124275YN', N'0020101615', N'DES01498853/A.001
AW12-BD4377LU1(B)', N'过滤器门盖', N'2024111476391', N'M240334', N'工程模', N'3', N'1', N'D+55', N'30', N'客户', N'5.0000', N'5.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244246', N'9249', N'202412310039', N'2174433', N'2174433', N'X04020287', N'后背板', N'干衣机后背板备模招标', N'M240336', N'工程模', N'2', N'1', N'D+25', N'100', N'客户', N'26.0000', N'15.3000', N'10.7000', NULL, N'开模 P1 P2  后2序借用旧模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244247', N'9250', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244276', N'9251', N'202412310108', N'XYJ-1124282', N'0180100963', N'DES01554523/A.001
GA120-BTQ78A9TU1', N'圆盖', N'2024122478147', N'M240337', N'工程模', N'4', N'1', N'D+45', N'130', N'客户', N'9.8000', N'4.6000', N'5.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244279', N'9252', N'202412310118', N'2457334', N'2457334', N'X04020439', N'后背板', N'88L干衣机项目钣金新开模招标', N'M240338', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'41.5000', N'28.6000', N'12.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244279', N'9253', N'202412310119', N'2457310', N'2457310', N'X04010636', N'侧板', N'88L干衣机项目钣金新开模招标', N'M240339', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'37.5000', N'26.1000', N'11.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244281', N'9254', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244289', N'9255', N'202412310130', N'XYJ-1124279YN', N'0030104063', N'DES01370760/A.001
AWM10-B316L(B)', N'DRUMSHEET', N'2024120277209', N'M240340', N'工程模', N'2', N'1', N'D+65', N'30', N'客户', N'34.0000', N'25.5000', N'8.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244296', N'9256', N'202412310134', N'XYJ-1124277YN', N'0030104025', N'DES01523950/A.001
AWM10-B316L(B)', N'法兰盘', N'2024112877044', N'M240341', N'工程模', N'3', N'1', N'D+60', N'30', N'客户', N'16.0000', N'10.4000', N'5.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244608', N'9257', N'202501040011', N'0020105124', N'0020105124', N'DES01553364/A.002', N'外壳后U型', N'2024122578271', N'M250001', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'126.0000', N'97.6000', N'28.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244618', N'9258', N'202501040042', N'XYJ-1125003', N'0030104074', N'DES01549597/A.001
XQS130-BEV77A3', N'内桶料片', N'2024122578192', N'M250002', N'工程模', N'2', N'1', N'D+60', N'40', N'客户', N'33.4000', N'25.7000', N'7.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244618', N'9259', N'202501040050', N'XYJ-1125005', N'0210100358', N'DES00875761/A.001', N'外壳前面板', N'2024121277547-2', N'M250003', N'工程模', N'6', N'1', N'D+45', N'30', N'客户', N'39.0000', N'17.1000', N'21.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244618', N'9260', N'202501040057', N'-', N'0180100907', N'DES01547739/A.001', N'前板', N'2024122378135', N'M250004', N'工程模', N'5', N'1', N'D+70', N'150', N'客户', N'73.0000', N'82.8000', N'-9.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244794', N'9261', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244794', N'9262', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244794', N'9263', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244794', N'9264', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244879', N'9265', N'202501070062', N'XYJ-1125012', N'0180100977AA', N'DES01553099/A.002
GA120-BTQ78A9TU1', N'侧板', N'2024122478014', N'M250005', N'工程模', N'1', N'1', N'D+64', N'30', N'客户', N'24.5000', N'20.8000', N'3.7000', NULL, N'新开 P4工序')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244879', N'9266', N'202501070064', N'XYJ-1125014', N'0180100979', N'DES01558919/A.001
CG S10BYTFBHKU1', N'侧板', N'2024122678274', N'M250006', N'工程模', N'1', N'1', N'D+64', N'30', N'客户', N'24.5000', N'22.8000', N'1.7000', NULL, N'新开 P4工序')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244879', N'9267', N'202501070063', N'XYJ-1125013', N'0180100974', N'DES01553565/A.002
CG S10BYTFBHKU1', N'侧板', N'2024122478031', N'M250007', N'工程模', N'1', N'1', N'D+64', N'30', N'客户', N'24.5000', N'20.4000', N'4.1000', NULL, N'新开 P4工序')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'244914', N'9268', N'202501070080', N'XYJ-1125015', N'0020105138', N'DES01562905/A.001
CS AB22SWTRLCU1', N'前板', N'2024122878371', N'M250008', N'工程模', N'5', N'1', N'D+65', N'120', N'客户', N'136.0000', N'133.1000', N'2.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245009', N'9269', N'202501080035', N' 429897', N' 429897', N'壁挂支架\RSAG6.162.50142\无卤\ROH', N'壁挂支架', N'XBJ20250106019', N'M250009', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'9.2000', N'5.8000', N'3.4000', N'0.6200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245009', N'9270', N'202501080036', N'1414169', N'1414169', N'底座连接支架\RSAG8.038.53471\ROH', N'底座连接支架', N'XBJ20250103006', N'M250010', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'18.0000', N'9.9000', N'8.1000', N'10.4000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245009', N'9271', N'202501080037', N'1413645', N'1413645', N'底座连接支架\RSAG8.038.53437\ROH', N'底座连接支架', N'XBJ20250103016', N'M250011', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'7.0000', N'5.0000', N'2.0000', N'7.6200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245253', N'9272', N'202501100054', N'铆接模', N'铆接模', N'黄岛中德海尔洗衣机前板0020813277B和门铰链加强板0020102352铆接在一起', N'0020813277B0020102352', N'自制', N'M250012', N'连续模', N'1', N'1', N'D+7', N'0', N'瑞利杰', N'0.0000', N'0.8000', N'-0.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245256', N'9273', N'202501100087', N'XYJ-1125027', N'0030103678', N'DES01561286/A
580-976迭代', N'箱体', N'2024122678316', N'M250013', N'工程模', N'2', N'1', N'D+55', N'30', N'客户', N'44.0000', N'39.9000', N'4.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245465', N'9274', N'202501130077', N'日本510', N'2461088', N'X04020441', N'防火罩上', N'日本510自投项目防火罩新开模招标', N'M250014', N'工程模', N'4', N'1', N'D+25', N'100', N'待定', N'6.7200', N'6.0000', N'0.7200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245465', N'9275', N'202501130078', N'日本510', N'2461090', N'X04020443', N'防火罩下', N'日本510自投项目防火罩新开模招标', N'M250015', N'工程模', N'3', N'1', N'D+25', N'100', N'待定', N'4.5400', N'4.0000', N'0.5400', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245594', N'9276', N'202501140053', N'前板', N'MST 70068298 N.O FRONT PNL GP', N'4300014409', N'前板', N'海尔----土耳其订单', N'M250016', N'工程模', N'5', N'1', N'2025/5/16', N'650', N'客户', N'26.6418', N'26.6418', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245609', N'9277', N'202501140070', N'自制简易模具', N'B2407010-11A1', N'惠普大盒子附件', N'惠普大盒子附件', N'自制简易模具
（接单钣金件）', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'0', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', NULL, N'内部自制模具 “0”代表价格免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245698', N'9278', N'202501150029', N'XYJ-1125039', N'0030104079', N'DES01553011/A.003
XQB130-MBSE35D6 V9041', N'内桶料片', N'2025010778307', N'M250017', N'工程模', N'3', N'1', N'D+50', N'130', N'客户', N'37.0000', N'33.3000', N'3.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245707', N'9279', N'202501150031', N'1414108', N'1414108', N'底座连接支架\RSAG8.038.53466\ROH', N'底座连接支架', N'XBJ20250113038', N'M250018', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'18.0000', N'6.9000', N'11.1000', N'9.7400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245707', N'9280', N'202501150032', N'1414376', N'1414376', N'底座连接支架RSAG8.038.53484', N'底座连接支架', N'XBJ20250111007', N'M250019', N'工程模', N'6', N'1', N'D+25', N'10', N'瑞利杰', N'18.0000', N'13.5000', N'4.5000', N'10.1100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245707', N'9281', N'202501150033', N'1414392', N'1414392', N'金属支架RSAG8.038.53488', N'金属支架', N'XBJ20250111007', N'M250020', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'17.0000', N'12.8000', N'4.2000', N'9.4100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245707', N'9282', N'202501150034', N'1414744', N'1414744', N'金属支架RSAG8.038.53521', N'金属支架', N'XBJ20250111007', N'M250021', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'8.5000', N'12.8000', N'-4.3000', N'4.1100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245707', N'9283', N'202501150035', N'1414750', N'1414750', N'金属支架RSAG8.038.53522', N'金属支架', N'XBJ20250111007', N'M250022', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'8.5000', N'12.8000', N'-4.3000', N'4.1100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'245891', N'9284', N'202501170016', N'XYJ-1125045', N'0030104047', N'DES01565157/A
XQB120-BS57A', N'内桶料片', N'2025010278509', N'M250023', N'工程模', N'2', N'1', N'D+55', N'30', N'客户', N'31.1000', N'25.5000', N'5.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246055', N'9285', N'202501180047', N'24629112464841', N'2462911
2464841', N'B05201532', N'左/右固定卡片', N'海河平嵌十字、法式项目新开左右固定卡片钣金模具', N'M250024', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'3.6000', N'3.1000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246399', N'9286', N'202501210058', N'1327073', N'1327073', N'光导管挡片', N'光导管挡片', N'XBJ20250116016', N'M250025', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'5.5000', N'2.6000', N'2.9000', N'0.6200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246399', N'9287', N'202501210059', N'1327074', N'1327074', N'光导管弹片', N'光导管弹片', N'XBJ20250116016', N'M250026', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'5.8000', N'3.1000', N'2.7000', N'0.6600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246399', N'9288', N'202501210060', N'1327079', N'1327079', N'RSAG8.038.10190', N'RSAG8.038.10190', N'XBJ20250116014', N'M250027', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'3.4000', N'1.1000', N'2.3000', N'0.2700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246453', N'9289', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246712', N'9290', N'202501230052', N'1413651', N'1413651', N'RSAG8.038.53438\黑\ROH
', N'金属支架', N'XBJ20250120019', N'M250028', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'8.5000', N'4.9000', N'3.6000', N'17.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246854', N'9291', N'202501240055', N'XYJ-1125059', N'0030104090', N'DES01563354/A.001
XQS110-MBDEV77B', N'内桶料片', N'2025011579047', N'M250029', N'工程模', N'2', N'1', N'D+50', N'110', N'客户', N'33.7000', N'23.4000', N'10.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246854', N'9292', N'202501240056', N'XYJ-1125060', N'0030103583', N'DES01579229/A
580扩容12KG', N'内桶料片', N'2025010978883', N'M250030', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'31.3000', N'23.3000', N'8.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246854', N'9293', N'202501240057', N'XYJ-1125063', N'0030101819L', N'DES01579253/A
MS100- BYD1528U1', N'箱体', N'2025011478891', N'M250031', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'46.0000', N'37.4000', N'8.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246854', N'9294', N'202501240058', N'XYJ-1125064', N'0030101819L', N'DES01579237/A
MS100- BYD1528U1', N'箱体', N'2025011478888', N'M250032', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'46.0000', N'37.4000', N'8.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246854', N'9295', N'202501240059', N'XYJ-1125066', N'0030101819L', N'DES01586458/A
EB120Z33Mate1', N'箱体', N'2025011579041', N'M250033', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'46.0000', N'37.4000', N'8.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246854', N'9296', N'202501240060', N'XYJ-1125065', N'0030101819L', N'DES01579225/A
EB120Z33Mate1', N'箱体', N'2025011478882', N'M250034', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'46.0000', N'37.4000', N'8.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'246933', N'9297', N'202501250021', N'1178692', N'1178692', N'RSAG8.038.5798', N'金属支架', N'-', N'M250035', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'1.5210', N'0.0000', N'1.5210', NULL, N'不开模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248164', N'9298', N'202502150001', N'A58WL-40019', N'A58WL-40019', N'ELECTRODE-DR', N'A58WL-40019', N'邮件', N'M250036', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'0.7000', N'0.4930', N'0.2070', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248178', N'9299', N'202502150039', N'XYJ-1125082', N'0180100907', N'M31125E9816A~F', N'前板', N'2025020679621', N'M250037', N'工程模', N'6', N'1', N'D+55', N'150', N'客户', N'85.0000', N'98.8000', N'-13.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248346', N'9300', N'202502170037', N'1309896', N'1309896', N'RSAG8.038.9607
11-显示板支架', N'显示板支架', N'邮件', N'M250038', N'工程模', N'2', N'1', N'D+25', N'10', N'客户', N'7.3600', N'5.1000', N'2.2600', NULL, N'复制模具T1合格后模具按照海信要求发到越南海信模具分摊海信视像原模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248346', N'9301', N'202502170038', N'1320959', N'1320959', N'金属支架\RSAG8.038 9881\中性\ROH\X1', N'金属支架', N'邮件', N'M250039', N'工程模', N'5', N'1', N'D+25', N'10', N'客户', N'9.2000', N'8.7000', N'0.5000', NULL, N'复制模具T1合格后模具按照海信要求发到越南海信模具分摊海信视像原模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248346', N'9302', N'202502170039', N'1321466', N'1321466', N'RSAG8.038.9897', N'金属支架', N'邮件', N'M250040', N'连续模', N'1', N'1', N'D+25', N'10', N'客户', N'13.8000', N'10.8000', N'3.0000', NULL, N'复制模具T1合格后模具按照海信要求发到越南海信模具分摊海信视像原模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248472', N'9303', N'202502180110', N'XYJ-1125084', N'0030104037', N'M31125E9834A~C ', N'法兰盘', N'2025011779200', N'M250041', N'工程模', N'3', N'1', N'D+50', N'30', N'客户', N'14.5000', N'10.2000', N'4.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248551', N'9304', N'202502190048', N'0020105109', N'0020105109', N'DES01594374/A', N'前板', N'2025011779192', N'M250042', N'工程模', N'5', N'1', N'D+45', N'30', N'客户', N'77.0000', N'70.8000', N'6.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248551', N'9305', N'202502190049', N'0020104868', N'0020104868', N'DES01594378/A', N'内筒后法兰', N'2025011779194', N'M250043', N'工程模', N'4', N'1', N'D+45', N'30', N'客户', N'48.0000', N'45.0000', N'3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'248797', N'9306', N'202502210016', N'C08056002', N'C08056002', N'平面过滤网
', N'平面过滤网', N'自制', N'M250044', N'工程模', N'5', N'1', N'D+20', N'0', N'瑞利杰', N'0.0000', N'11.4000', N'-11.4000', NULL, N'自制 免费')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249047', N'9307', N'202502240062', N'XYJ-1125090', N'0030101935', N'M31125E9887A~B', N'箱体', N'2025021179385', N'M250045', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'45.0000', N'35.3000', N'9.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249275', N'9308', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249275', N'9309', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249471', N'9310', N'202502280007', N'1417025', N'1417025', N'RSAG8.038.53798\ROH
', N'内部壁挂', N'XBJ20250218002', N'M250046', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'8.7000', N'5.0000', N'3.7000', N'2.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249714', N'9311', N'202503030021', N'XYJ-1125106', N'0020105280', N'DES01565553/A.002
XQGL120-MBDB697SU1', N'前板', N'2025010778721', N'M250047', N'工程模', N'7', N'1', N'D+50', N'80', N'客户', N'159.0000', N'107.5000', N'51.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249946', N'9312', N'202503050016', N'7D9Q1-40004', N'7D9Q1-40004', N'GROUND EARTH-GUIDE PAPER', N'7D9Q1-40004', N'邮件', N'M250048', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.4500', N'0.4029', N'0.0471', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249946', N'9313', N'202503050017', N'7D9U2-40037', N'7D9U2-40037', N'BRACKET-HOLDER SPRING', N'7D9U2-40037', N'邮件', N'M250049', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.4200', N'0.3614', N'0.0586', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249946', N'9314', N'202503050018', N'7D9U2-40039', N'7D9U2-40039', N'PLATE-HOOK COVER', N'7D9U2-40039', N'邮件', N'M250050', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.4000', N'0.3214', N'0.0786', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249946', N'9315', N'202503050019', N'7D9U1-00003', N'7D9U1-00003', N'BRACKET DRIVE DEVE', N'7D9U1-00003', N'邮件', N'M250051', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'1.5000', N'1.2743', N'0.2257', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'249946', N'9316', N'202503050020', N'7D9U2-00008', N'7D9U2-00008', N'BRACKET-DEVE', N'7D9U2-00008', N'邮件', N'M250052', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'0.7000', N'0.5986', N'0.1014', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250005', N'9317', N'202503060006', N'2465371', N'2465371', N'X04020447', N'前板', N'邮件3i产品前板模具新开模', N'M250056', N'工程模', N'6', N'1', N'D+25', N'100', N'待定', N'88.0000', N'76.4000', N'11.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250022', N'9318', N'202503060032', N'XYJ-1125110', N'0030103520', N'DES01634000/A
550新平台扩容10kg', N'内桶料片', N'2025021880061', N'M250053', N'工程模', N'2', N'1', N'D+35', N'30', N'客户', N'29.0000', N'23.4000', N'5.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250022', N'9319', N'202503060033', N'XYJ-1125122', N'0020105319', N'DES01565156/A.005
XQGL120-MBDB697SU1', N'后背盖板', N'2025010778607', N'M250054', N'连续模', N'1', N'1', N'2025/04/20', N'80', N'客户', N'2.9800', N'2.9000', N'0.0800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250022', N'9320', N'202503060034', N'XYJ-1125122', N'0020105298', N'DES01565156/A.005
XQGL120-MBDB697SU1', N'外壳后U型', N'2025010778501', N'M250055', N'工程模', N'5', N'1', N'2025/04/20', N'80', N'客户', N'133.0000', N'97.6000', N'35.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250041', N'9321', N'202503060062', N'前盖', N'2021745', N'前盖拉伸铜合金（安博科）', N'  内筒前盖', N'邮件', N'M250057', N'工程模', N'4', N'1', N'D+25', N'100', N'瑞利杰', N'32.0000', N'28.4000', N'3.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250041', N'9322', N'202503060063', N'后盖', N'1913801', N'后盖拉伸铜合金（安博科', N'  内筒后盖', N'邮件', N'M250058', N'工程模', N'3', N'1', N'D+25', N'100', N'瑞利杰', N'38.0000', N'33.8000', N'4.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250117', N'9323', N'202503070009', N'XYJ-1125108', N'0030104094', N'DES01639739/A.001
HWM180-B2138B 泰国', N'内桶料片', N'2025022480301', N'M250059', N'工程模', N'2', N'1', N'D+40', N'110', N'客户', N'30.5000', N'23.4000', N'7.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250123', N'9324', N'202503070011', N'XYJ-1125129', N'0020105347', N'DES01642577/A.001
LFDR0710ISB0 阿根廷', N'外壳后U型', N'2025022680372', N'M250060', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'126.0000', N'93.1000', N'32.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250334', N'9325', N'202503100113', N'1327076', N'1327076', N'照明主盖板 ', N'照明主盖板 ', N'邮件 派生', N'M250061', N'连续模', N'1', N'1', N'D+25', N'20', N'瑞利杰', N'2.6000', N'1.4000', N'1.2000', NULL, N'新开P1落料模P2冲孔与M240075共用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250572', N'9326', N'202503120064', N'1417629 主件', N'1417629', N'RSAG8.038.53823', N'底座连接支架', N'XBJ20250228001', N'M250062', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'15.0000', N'9.2000', N'5.8000', N'10.0000', N'1417629 组合件 主件+附件配套发货。')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250572', N'9327', N'202503120065', N'1417629 附件', N'1417629', N'RSAG8.038.53823', N'底座连接支架附件', N'XBJ20250228001', N'M250063', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'3.0000', N'2.1000', N'0.9000', N'0.0000', N'1417629 组合件 主件+附件配套发货。')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250630', N'9328', N'202503130023', N'XYJ-1125148', N'0020105345', N'DES01632765/A.002
XQG100-PBLEG75NU1', N'外壳后U型', N'2025030880783', N'M250064', N'工程模', N'6', N'1', N'D+55', N'30', N'客户', N'158.0000', N'123.0000', N'35.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250630', N'9329', N'202503130024', N'XYJ-1125147', N'0020105346', N'DES01605116/A.001
XQG130-ABLNEU78AU1', N'外壳后U型', N'2025030880782', N'M250065', N'工程模', N'6', N'1', N'D+55', N'30', N'客户', N'162.0000', N'130.9000', N'31.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250630', N'9330', N'202503130025', N'XYJ-1125149', N'0020105485', N'DES01668564/A.001
HW80-BP14357TU1 荷比卢', N'外壳后U型', N'2025030780758', N'M250066', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'125.0000', N'87.6000', N'37.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250630', N'9331', N'202503130026', N'XYJ-1125146', N'0020104805', N'DES01651516/A
K/KDD/FT/FTT/二代通用', N'后背盖板', N'2025030380565', N'M250067', N'连续模', N'1', N'1', N'D+45', N'30', N'客户', N'2.9800', N'3.2000', N'-0.2200', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250745', N'9332', N'202503140107', N'1418174', N'1418174', N'
RSAG8.038.53949\ROH
', N'内部壁挂', N'XBJ20250311031', N'M250068', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'8.0000', N'4.4000', N'3.6000', N'2.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250745', N'9333', N'202503140108', N'1414284', N'1414284', N'\RSAG8.038.53482\ROH
', N'底座连接支架', N'XBJ20250310029', N'M250069', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'29.8000', N'20.9000', N'8.9000', N'2.9400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'250745', N'9334', N'202503140109', N'1418125', N'1418125', N'\RSAG8.038.53596\ROH', N'内部壁挂', N'XBJ20250310029', N'M250070', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'9.2000', N'6.9000', N'2.3000', N'0.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251143', N'9335', N'202503190072', N'2249070', N'2249070', N'B04061418 ', N'加强衬板', N'邮件', N'M250071', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'2.6600', N'2.8000', N'-0.1400', NULL, N'复制模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251143', N'9336', N'202503190073', N'2288695', N'2288695', N'B04131336', N'接水槽', N'邮件', N'M250072', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'8.2175', N'9.1000', N'-0.8825', NULL, N'复制模')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251309', N'9337', N'202503210030', N'XYJ-1125161', N'0020105283', N'DES01671511/A.002
XQGL120-MBDB697SU1', N'过滤器门盖', N'2025031380990', N'M250073', N'工程模', N'2', N'1', N'D+34', N'80', N'客户', N'4.5000', N'3.8000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251401', N'9338', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251480', N'9339', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251646', N'9340', N'202503240021', N'XYJ-1125162', N'0020105480', N'DES01678411/A.003
WDSF0110614AW 英国', N'前板 ', N'2025031581038', N'M250074', N'工程模', N'5', N'1', N'D+65', N'30', N'客户', N'78.0000', N'78.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9341', N'202503260007', N'XYJ-1125172', N'0020104692', N'DES01669426/A
676/25T', N'前板', N'2025031880744', N'M250075', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'70.0000', N'70.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9342', N'202503260008', N'XYJ-1125172', N'0020104692', N'DES01683490/A.002
676/25T', N'前板', N'2025031881166', N'M250076', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'70.0000', N'70.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9343', N'202503260009', N'XYJ-1125173', N'0020104692', N'DES01668538/A
EG100MAX29S', N'前板', N'2025031880712', N'M250077', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'70.0000', N'70.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9344', N'202503260010', N'XYJ-1125174', N'0020104692', N'DES01669427/A
K29/600/507/25T/533', N'前板', N'2025031880745', N'M250078', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'70.0000', N'70.0000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9345', N'202503260011', N'XYJ-1125168ELS', N'0020102444', N'DES01522514/A
HW80-BP14969AE（独联体）', N'外壳后U型+后背盖板1', N'2024112776967', N'M250079', N'工程模', N'5', N'1', N'D+65', N'30', N'客户', N'93.0000', N'97.6000', N'-4.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9346', N'202503260012', N'XYJ-1125171', N'0020105345', N'DES01683329/A
K/FTT', N'外壳后U型', N'2025031881156', N'M250080', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'127.7000', N'101.0000', N'26.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9347', N'202503260013', N'XYJ-1125171', N'0020105345', N'DES01683571/A
K/FTT', N'外壳后U型1', N'2025031981205', N'M250081', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'127.7000', N'101.0000', N'26.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251847', N'9348', N'202503260014', N'XYJ-1125171', N'0020105345', N'DES01683576/A
K/FTT', N'外壳后U型2', N'2025031981205', N'M250082', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'127.7000', N'101.0000', N'26.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'251957', N'9349', N'202503270011', N'A7AH1010-00A', N'A7AH1010-00A', N'A7AH1010-00A', N'A7AH1010-00A', N'自制', N'M250083', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'9.5000', N'-9.5000', NULL, N'免费自制目的：自动化连体，提高工作效率')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252043', N'9350', N'202503280029', N'XYJ-1125178', N'0020104803', N'DES01688335/A
FTT/FT10kg非烘', N'外壳后U型', N'2025032081254', N'M250084', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'123.0000', N'98.5000', N'24.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252043', N'9351', N'202503280030', N'XYJ-1125177', N'0020105345', N'DES01688312/A
K/KDD/FT烘/FTT烘', N'外壳后U型', N'2025032081250', N'M250085', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'127.7000', N'101.0000', N'26.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252087', N'9352', N'202503280132', N'XYJ-1125176', N'0020105345', N'DES01692417/A
EG100MATE29S', N'外壳后U型', N'2025032181308', N'M250086', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'127.7000', N'101.0000', N'26.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252370', N'9353', N'202504010056', N'XYJ-1125191', N'0020105345', N'DES01693452/A
XQG100-PBLEG75NU1', N'外壳后U型', N'2025032481364', N'M250087', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'127.7000', N'101.0000', N'26.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252635', N'9354', N'202504030047', N'2467814', N'2467814', N'B04041578', N'箱底顶板', N'淮河双系统加强铁等5副模具', N'M250088', N'工程模', N'3', N'1', N'D+25', N'100', N'客户', N'9.0000', N'8.8000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252635', N'9355', N'202504030048', N'2315977', N'2315977', N'B01041790', N'中前梁部件', N'淮河双系统加强铁等5副模具', N'M250089', N'工程模', N'6', N'1', N'D+25', N'100', N'客户', N'22.0000', N'20.6000', N'1.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252635', N'9356', N'202504030049', N'2467826', N'2467826', N'B04091420', N'压缩机支撑板', N'淮河双系统加强铁等5副模具', N'M250090', N'工程模', N'5', N'1', N'D+25', N'100', N'客户', N'19.0000', N'18.8000', N'0.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252635', N'9357', N'202504030050', N'2408316', N'2408316', N'B04111564-002', N'主控板盒盖', N'淮河双系统加强铁等5副模具', N'M250091', N'工程模', N'5', N'1', N'D+25', N'100', N'客户', N'10.4000', N'9.9000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252635', N'9358', N'202504030051', N'24678202467823', N'2467820
2467823', N'B04051493/B04051493', N'左/右侧板加强板', N'淮河双系统加强铁等5副模具', N'M250092', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'15.0000', N'14.9000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252870', N'9359', N'202504060072', N'1419211', N'1419211', N'RSAG8.038.54194\中性\ROH', N'金属支架', N'XBJ20250326028', N'M250093', N'工程模', N'3', N'1', N'D+25', N'10', N'瑞利杰', N'4.5000', N'2.9000', N'1.6000', N'3.0100', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'252940', N'9360', N'202504070045', N'XYJ-1125197', N'0020105421', N'DES01590252/A.001
FM2060WG', N'前板装饰件', N'2025022080027', N'M250094', N'工程模', N'5', N'1', N'D+40', N'30', N'客户', N'32.0000', N'27.4000', N'4.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'253488', N'9361', N'202504110036', N'XYJ-1125210', N'0020105480', N'DES01702087/A
G10090HBD12S', N'前板', N'2025033181550', N'M250095', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'74.0000', N'69.6000', N'4.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'253488', N'9362', N'202504110037', N'XYJ-1125211', N'0020105346', N'DES01702018/A
XQG130-ABLNEU78AU1', N'外壳后U型', N'2025032881544', N'M250096', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'127.7000', N'107.6000', N'20.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'253711', N'9363', N'202504140075', N'2021050
2021052', N'2021050
2021052', N'新开 P1 P5
事由：模具丢失 （客户要移模））', N'连接板', N'邮件', N'系统生成', N'工程模', N'2', N'1', N'D+7', N'0', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', NULL, N'新开 P1 P5
事由：模具丢失 （客户要移模））
模具成本未核算')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'253711', N'9364', N'202504140076', N'2021234
2021248', N'2021234
2021248', N'新开P2
事由：模具丢失 （客户要移模））', N'连接板', N'邮件', N'系统生成', N'工程模', N'1', N'1', N'D+7', N'0', N'瑞利杰', N'0.0000', N'0.0000', N'0.0000', NULL, N'新开P2
事由：模具丢失 （客户要移模））
"模具成本未核算')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'254179', N'9365', N'202504180019', N'XYJ-1125217', N'0020105480', N'DES01717563/A
K', N'前板', N'2025041282036', N'M250097', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'74.0000', N'69.6000', N'4.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'255821', N'9366', N'202504240007', N'1420269', N'1420269', N'金属支架\RSAG8.038.54217\中性\ROH
', N'金属支架', N'XBJ20250419006', N'M250098', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'7.5000', N'2.4000', N'5.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'255821', N'9367', N'202504240008', N'1420255', N'1420255', N'金属支架RSAG8.038.54216\中性\Z\ROH', N'金属支架', N'XBJ20250419006', N'M250099', N'连续模', N'1', N'1', N'D+25', N'10', N'新兴', N'7.3000', N'2.3000', N'5.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'255821', N'9368', N'202504240011', N'1420424', N'1420424', N'金属支架\RSAG8.038.54219\中性\ROH
', N'金属支架', N'XBJ20250419006', N'M250100', N'工程模', N'3', N'1', N'D+25', N'10', N'瑞利杰', N'8.1000', N'2.7000', N'5.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'255821', N'9369', N'202504240009', N'1219533', N'1219533', N'金属支架\RSAG8.038.7449\中性\ROH', N'金属支架', N'文件', N'M250101', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.9000', N'5.0000', N'-0.1000', NULL, N'外协传智已开模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'256253', N'9370', N'202504270057', N'XYJ-1125234', N'0020105346', N'DES01726165/A.001
XQG130-ABLNEU78AU1', N'外壳后U型', N'2025041882263', N'M250102', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'127.7000', N'107.6000', N'20.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'256639', N'9371', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'257074', N'9372', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'257233', N'9373', N'202505080029', N'XYJ-1125250', N'0020105039', N'DES01737276/A
XQGL120-BLDV696SU1', N'外壳右侧板+外壳左侧板', N'2025042882651', N'M250103', N'工程模', N'3', N'1', N'D+45', N'30', N'客户', N'77.5000', N'65.0000', N'12.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'257242', N'9374', N'202505080060', N'XYJ-1125251', N'0020105020', N'DES01737416/A
XQGL120-BLDV696SU1', N'前板', N'2025042882656', N'M250104', N'工程模', N'7', N'1', N'D+55', N'30', N'客户', N'143.3000', N'108.1000', N'35.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'257242', N'9375', N'202505080061', N'XYJ-1125251', N'0020105040', N'DES01739491/A
XQGL125-MBLDE697WU1', N'过滤器门盖', N'2025043082744', N'M250105', N'工程模', N'3', N'1', N'D+45', N'30', N'客户', N'4.6000', N'3.5000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'257599', N'9376', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'257599', N'9377', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258175', N'9378', N'202505170019', N'8193内筒前盖', N'12238100008193', N'MFN100-UU1205B_D02E-EU_NC-301032', N'8193前盖', N'MPP2505160104', N'M250106', N'工程模', N'4', N'1', N'D+45', N'0', N'客户', N'41.3000', N'26.9000', N'14.4000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258409', N'9379', N'202505200064', N'XYJ-1125274', N'0020104805', N'DES01726788/A
K/KDD/FT/FTT/二代通用', N'后背盖板', N'2025041882321', N'M250107', N'连续模', N'1', N'1', N'D+38', N'30', N'客户', N'2.9800', N'2.9000', N'0.0800', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9380', N'202505200081', N'滚筒洗衣机海外FR项目', N'F41070006', N'F41070006', N'N550上支架模具', N'邮件', N'M250108', N'工程模', N'3', N'1', N'D+45', N'0', N'客户', N'10.3000', N'7.6000', N'2.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9381', N'202505200082', N'滚筒洗衣机海外FR项目', N'F41080009', N'F41080009', N'N550下支架模具', N'邮件', N'M250109', N'工程模', N'4', N'1', N'D+45', N'0', N'客户', N'15.7000', N'12.1000', N'3.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9382', N'202505200083', N'滚筒洗衣机海外FR项目', N'F41050008', N'F41050008', N'上左右撑板模具（1+1结构）', N'邮件', N'M250110', N'工程模', N'3', N'1', N'D+45', N'0', N'客户', N'10.0000', N'6.9000', N'3.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9383', N'202505200084', N'滚筒洗衣机海外FR项目', N'F41060003+F41060004', N'F41060003+F41060004', N'下左右撑板模具（1+1结构）', N'邮件', N'M250111', N'工程模', N'5', N'1', N'D+45', N'0', N'客户', N'20.8000', N'15.7000', N'5.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9384', N'202505200085', N'滚筒洗衣机海外FR项目', N'F41140009', N'F41140009', N'门加强板-46塑料门模具', N'邮件', N'M250112', N'工程模', N'2', N'1', N'D+45', N'0', N'客户', N'3.7000', N'2.1000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9385', N'202505200086', N'滚筒洗衣机海外FR项目', N'F41140003', N'F41140003', N'门加强板-46/58玻璃门模具', N'邮件', N'M250113', N'工程模', N'3', N'1', N'D+45', N'0', N'客户', N'9.5000', N'6.2000', N'3.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9386', N'202505200087', N'滚筒洗衣机海外FR项目', N'F41130001', N'F41130001', N'加热器支架模具', N'邮件', N'M250114', N'工程模', N'4', N'1', N'D+45', N'0', N'客户', N'6.0000', N'4.2000', N'1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9387', N'202505200088', N'滚筒洗衣机海外FR项目', N'F31400005', N'F31400005', N'排水管管卡模具', N'邮件', N'M250115', N'工程模', N'2', N'1', N'D+45', N'0', N'客户', N'3.0000', N'2.1000', N'0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258505', N'9388', N'202505200089', N'滚筒洗衣机海外FR项目', N'F31500016', N'F31500016', N'排水盖板模具', N'邮件', N'M250116', N'工程模', N'3', N'1', N'D+45', N'0', N'客户', N'6.0000', N'3.5000', N'2.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258798', N'9389', N'202505240017', N'2489638', N'2489638', N'X04010655', N'箱体', N'70L-DD大直径项目箱体新开模招标', N'M250117', N'工程模', N'4', N'1', N'D+25', N'100', N'待定', N'115.0000', N'90.0000', N'25.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258798', N'9390', N'202505240018', N'2490542', N'2490542', N'X04020470', N'前板', N'1i新外观钣金模具新开模招标', N'M250118', N'工程模', N'6', N'1', N'D+25', N'100', N'待定', N'90.0000', N'77.7000', N'12.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258798', N'9391', N'202505240019', N'2490640', N'2490640', N'X05071432', N'排水泵门盖', N'1i新外观钣金模具新开模招标', N'M250119', N'工程模', N'2', N'1', N'D+25', N'100', N'待定', N'6.8000', N'2.3000', N'4.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258798', N'9392', N'202505240020', N'2490653', N'2490653', N'X01060845', N'门盖组件', N'1i新外观钣金模具新开模招标', N'M250120', N'连续模', N'1', N'1', N'D+25', N'100', N'待定', N'0.9000', N'1.0000', N'-0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'258808', N'9393', N'202505240030', N'XYJ-1125276', N'0030104026', N'DES01556948/A
XQB100-BZ23D', N'内桶料片2', N'2024122578248', N'M250121', N'工程模', N'2', N'1', N'D+55', N'30', N'客户', N'29.4000', N'24.3000', N'5.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'259507', N'9394', N'202506020023', N'XYJ-1125286', N'0160100041', N'ES01749035/A.001
SGDZ136-2306UZ', N'主控板', N'2025051683082 ', N'M250122', N'工程模', N'6', N'1', N'D+38', N'30', N'客户', N'32.0000', N'29.4000', N'2.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'259642', N'9395', N'202506030075', N'BCD- -568', N'2464841', N'B05201532-002', N'导轨固定板模具', N'新淮河法式双系统BCD- -568导轨固定板模具', N'M250123', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'3.4000', N'2.8000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'259642', N'9396', N'202506030076', N'BCD- -568', N'2462911', N'B05201532', N'导轨固定板模具', N'新淮河法式双系统BCD- -568导轨固定板模具', N'M250124', N'连续模', N'1', N'1', N'D+25', N'100', N'客户', N'3.4000', N'2.8000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'259656', N'9397', N'202506030091', N'加强衬板', N'2359047', N'B04071431', N'加强衬板', N'新淮河法式双系统加强衬板', N'M250125', N'工程模', N'2', N'1', N'D+25', N'100', N'客户', N'3.5000', N'2.0000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'259662', N'9398', N'202506030096', N'XYJ-1125289', N'0030100737', N'DES00711571/J.001
JW-W55G(W) 日本', N'钣金箱体 ', N'2025042482468', N'M250126', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'40.0000', N'37.6000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'259725', N'9399', N'202506040031', N'815819', N'815819', N'815819', N' 后法兰', N'邮件', N'M250127', N'工程模', N'3', N'1', N'2025/7/31', N'20', N'瑞利杰', N'5.7931', N'7.9290', N'-2.1359', N'2.6600', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'259958', N'9400', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'260872', N'9401', N'202506160034', N'0020105697', N'0020105697', N'DES01795340/A.001', N'铁台面板', N'2025061384230', N'M250128', N'工程模', N'6', N'1', N'D+20', N'100', N'客户', N'0.0000', N'50.8000', N'-50.8000', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261553', N'9402', N'202506240018', N'W1660-40003', N'W1660-40003', N'ELECTRODE-CR', N'W1660-40003 ', N'DFM 작성 요청 건): [T-mono_CR] PRESS 1종 금형 제작 업무 협조 요청의', N'M250129', N'连续模', N'1', N'1', N'D+25', N'10', N'起和', N'0.0000', N'0.4090', N'-0.4090', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261667', N'9403', N'202506250092', N'前板', N'2096518', N'X04020218', N'前板', N'前板一二序备模', N'M250130', N'工程模', N'2', N'1', N'D+25', N'100', N'瑞利杰', N'40.0000', N'32.9000', N'7.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9404', N'202506250062', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221198', N'H7A09856A-J/左侧盖板', N'H7A09856A-J/左侧盖板', N'邮件', N'M250131', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'43.8000', N'46.4000', N'-2.6000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9405', N'202506250063', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221200', N'H7A09856B-J/左侧盖板', N'H7A09856B-J/左侧盖板', N'邮件', N'M250132', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'31.4000', N'33.3000', N'-1.9000', NULL, N'量产处：青岛瑞利杰长沙工厂 P3 P6不开模借用A')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9406', N'202506250064', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221260', N'H7A09861A-J/左侧盖板', N'H7A09861A-J/左侧盖板', N'邮件', N'M250133', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'35.9000', N'35.3000', N'0.6000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9407', N'202506250065', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221261', N'H7A09861B-J/左侧盖板', N'H7A09861B-J/左侧盖板', N'邮件', N'M250134', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'24.8000', N'25.4000', N'-0.6000', NULL, N'量产处：青岛瑞利杰长沙工厂P3 P6不开模借用A')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9408', N'202506250066', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221373
1221392', N'H7A09867A-J/底板/通用/DC53-Z40/40-O/灰/喷涂
H7A09867B-J/底板/通用/DC53-Z40/40-O/灰/喷涂', N'H7A09867A-J/底板/通用/DC53-Z40/40-O/灰/喷涂H7A09867B-J/底', N'邮件', N'M250135', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'30.7000', N'25.6000', N'5.1000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9409', N'202506250067', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1220863', N'H7B12445A-J/电机支架', N'H7B12445A-J/电机支架', N'邮件', N'M250136', N'工程模', N'8', N'1', N'D+40', N'20', N'瑞利杰', N'42.4000', N'47.2000', N'-4.8000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9410', N'202506250068', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221752', N'H7B12445B-J/电机支架', N'H7B12445B-J/电机支架', N'邮件', N'M250137', N'工程模', N'8', N'1', N'D+40', N'20', N'瑞利杰', N'14.1000', N'11.7000', N'2.4000', NULL, N'量产处：青岛瑞利杰长沙工厂P1 P2 P4 P5 P7 P8不开模借用A')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9411', N'202506250069', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1220872', N'H7B12448A-J/上盖板/通用/DC53-Z40/40-O/灰/喷涂', N'H7B12448A-J/上盖板/通用/DC53-Z40/40-O/灰/喷涂', N'邮件', N'M250138', N'工程模', N'6', N'1', N'D+40', N'20', N'瑞利杰', N'47.0000', N'54.9000', N'-7.9000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9412', N'202506250070', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221478', N'H7B12492A-J/电机支架', N'H7B12492A-J/电机支架', N'邮件', N'M250139', N'工程模', N'8', N'1', N'D+40', N'20', N'瑞利杰', N'52.3000', N'58.4000', N'-6.1000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9413', N'202506250071', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1220864', N'H7C16207A-J/电机支架', N'H7C16207A-J/电机支架', N'邮件', N'M250140', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'7.4000', N'6.7000', N'0.7000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9414', N'202506250072', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包1', N'1221370', N'H7D39126A-J/底脚/通用/DC53-Z40/40-O/灰/喷涂', N'H7D39126A-J/底脚/通用/DC53-Z40/40-O/灰/喷涂', N'邮件', N'M250141', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'17.1000', N'15.8900', N'1.2100', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9415', N'202506250073', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1200367', N'H7B11621A-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11621A-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250142', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'21.9000', N'33.3000', N'-11.4000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9416', N'202506250074', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1232952', N'H7B11621B-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11621B-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250143', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'9.5000', N'8.4000', N'1.1000', NULL, N'量产处：青岛瑞利杰长沙工厂P2 P3 P4不开模借用A')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9417', N'202506250075', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1200372', N'H7B11622A-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11622A-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250144', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'46.8000', N'36.4000', N'10.4000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9418', N'202506250076', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1232953', N'H7B11622B-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11622B-J/上盖板/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250145', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'11.4000', N'9.5000', N'1.9000', NULL, N'量产处：青岛瑞利杰长沙工厂P2 P3 P4不开模借用A')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9419', N'202506250077', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226784', N'H7C14757B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14757B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250146', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'12.0000', N'15.0000', N'-3.0000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9420', N'202506250078', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228715', N'H7C14757C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14757C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250147', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'7.2000', N'7.8000', N'-0.6000', NULL, N'量产处：青岛瑞利杰长沙工厂P3 P4不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9421', N'202506250079', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226823', N'H7C14758B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14758B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250148', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'17.2000', N'16.0000', N'1.2000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9422', N'202506250080', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228739', N'H7C14758C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14758C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250149', N'工程模', N'2', N'1', N'D+40', N'20', N'瑞利杰', N'9.5000', N'8.3000', N'1.2000', NULL, N'量产处：青岛瑞利杰长沙工厂P3 P4不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9423', N'202506250081', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226887', N'H7C14759B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14759B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250150', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'19.4000', N'20.4000', N'-1.0000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9424', N'202506250082', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228747', N'H7C14759C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14759C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250151', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'10.0000', N'10.5000', N'-0.5000', NULL, N'量产处：青岛瑞利杰长沙工厂P3 P4不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9425', N'202506250083', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226897', N'H7C14760B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14760B-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250152', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'34.2000', N'24.8000', N'9.4000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9426', N'202506250084', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228760', N'H7C14760C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14760C-J/下前盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250153', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'12.4000', N'12.7000', N'-0.3000', NULL, N'量产处：青岛瑞利杰长沙工厂P3 P4不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9427', N'202506250085', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226785', N'H7C14761B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14761B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250154', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'17.0000', N'12.5000', N'4.5000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9428', N'202506250094', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228716', N'H7C14761C-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14761C-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250155', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'6.2000', N'2.7000', N'3.5000', NULL, N'量产处：青岛瑞利杰长沙工厂P2 P3 P4 P5 不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9429', N'202506250086', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226884', N'H7C14762B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14762B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250156', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'17.9000', N'15.0000', N'2.9000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9430', N'202506250087', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228741', N'H7C14762C-J/下后盖板/通用/DC', N'H7C14762C-J/下后盖板/通用/DC', N'邮件', N'M250157', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'7.0000', N'3.2000', N'3.8000', NULL, N'量产处：青岛瑞利杰长沙工厂P2 P3 P4 P5 不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9431', N'202506250088', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226891', N'H7C14763B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14763B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250158', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'21.1000', N'20.0000', N'1.1000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9432', N'202506250089', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228749', N'H7C14763C-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14763C-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250159', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'7.7000', N'4.2000', N'3.5000', NULL, N'量产处：青岛瑞利杰长沙工厂P2 P3 P4 P5 不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9433', N'202506250090', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1226902', N'H7C14764B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14764B-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250160', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'25.1649', N'25.0000', N'0.1649', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261710', N'9434', N'202506250091', N'HNMJ-25007-投标报价标-长沙四期工厂备份模具-钣金-A2-包2', N'1228753', N'H7C14764C-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'H7C14764C-J/下后盖板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250161', N'工程模', N'5', N'1', N'D+40', N'20', N'瑞利杰', N'8.0000', N'5.2000', N'2.8000', NULL, N'量产处：青岛瑞利杰长沙工厂P2 P3 P4 P5 不开模借用B')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9435', N'202506250040', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1220932', N'H7B12451A-J/电器盒板A', N'H7B12451A-J/电器盒板A', N'邮件', N'M250162', N'工程模', N'8', N'1', N'D+40', N'20', N'瑞利杰', N'30.2000', N'31.3000', N'-1.1000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9436', N'202506250041', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1222594', N'H7B12552A-J/端板', N'H7B12552A-J/端板', N'邮件', N'M250163', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'7.6000', N'7.2000', N'0.4000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9437', N'202506250042', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1221210', N'H7C16247A-J/固定板/DC53D-Z60/60-C5/固定/无处理', N'H7C16247A-J/固定板/DC53D-Z60/60-C5/固定/无处理', N'邮件', N'M250164', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'6.3600', N'6.5000', N'-0.1400', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9438', N'202506250043', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1222470', N'H7C16334A-J/固定板/DC53D-Z60/60-C5/固定/无处理', N'H7C16334A-J/固定板/DC53D-Z60/60-C5/固定/无处理', N'邮件', N'M250165', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'6.2500', N'6.5000', N'-0.2500', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9439', N'202506250044', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1220910', N'H7D38958A-J/电器盒板', N'H7D38958A-J/电器盒板', N'邮件', N'M250166', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'10.2600', N'10.4700', N'-0.2100', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9440', N'202506250045', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1222374', N'H7D39476A-J/电器盒板/通用/DC51D-Z60/60-C5/银白', N'H7D39476A-J/电器盒板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250167', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'9.5000', N'7.6500', N'1.8500', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9441', N'202506250046', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1224013', N'H7D39910A-J/电器盒板/通用/DC51D-Z60/60-C5/银白', N'H7D39910A-J/电器盒板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250168', N'工程模', N'4', N'1', N'D+40', N'20', N'瑞利杰', N'2.4700', N'3.0000', N'-0.5300', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9442', N'202506250047', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200391', N'H7B11623A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11623A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250169', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'19.9500', N'20.8000', N'-0.8500', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9443', N'202506250048', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200392', N'H7B11624A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11624A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250170', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'19.9500', N'22.2000', N'-2.2500', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9444', N'202506250049', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200393', N'H7B11625A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11625A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250171', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'23.7500', N'25.5000', N'-1.7500', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9445', N'202506250050', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200395', N'H7B11627A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'H7B11627A-J/出风口/通用/DC51D-Z60/60-C5/银白/镀锌', N'邮件', N'M250172', N'工程模', N'7', N'1', N'D+40', N'20', N'瑞利杰', N'28.5000', N'31.3000', N'-2.8000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9446', N'202506250051', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200180', N'H7C14738A-J/电器盒板/通用/DC51D-Z60/60-C5/银白', N'H7C14738A-J/电器盒板/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250173', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'10.0000', N'13.0000', N'-3.0000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9447', N'202506250052', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1031645', N'H7D03764A-J/吊钩/NRPIZ40C01/镀锌板/银白色/镀锌', N'H7D03764A-J/吊钩/NRPIZ40C01/镀锌板/银白色/镀锌', N'邮件', N'M250174', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'4.8000', N'7.1500', N'-2.3500', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9448', N'202506250053', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1031645', N'H7D03764A-J/吊钩/NRPIZ40C01/镀锌板/银白色/镀锌', N'H7D03764A-J/吊钩/NRPIZ40C01/镀锌板/银白色/镀锌', N'邮件', N'M250175', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'4.8000', N'7.1500', N'-2.3500', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9449', N'202506250054', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1135431', N'H7D20568A-J/固定板', N'H7D20568A-J/固定板', N'邮件', N'M250176', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'2.0900', N'2.8300', N'-0.7400', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9450', N'202506250055', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200179', N'H7D34883A-J/电器盒盖/通用/DC51D-Z60/60-C5/银白', N'H7D34883A-J/电器盒盖/通用/DC51D-Z60/60-C5/银白', N'邮件', N'M250177', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'9.3000', N'11.5000', N'-2.2000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9451', N'202506250056', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200187', N'H7D34886A-J 法兰边框', N'H7D34886A-J 法兰边框', N'邮件', N'M250178', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'4.7000', N'4.3000', N'0.4000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9452', N'202506250057', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200482', N'H7D34920A-J法兰卡槽', N'H7D34920A-J法兰卡槽', N'邮件', N'M250179', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'3.1000', N'2.3000', N'0.8000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9453', N'202506250058', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1200670', N'H7D34961A-J/固定板/DC51D-Z60/60-C5/连接/镀锌', N'H7D34961A-J/固定板/DC51D-Z60/60-C5/连接/镀锌', N'邮件', N'M250180', N'连续模', N'1', N'1', N'D+40', N'20', N'瑞利杰', N'2.5000', N'2.1300', N'0.3700', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261712', N'9454', N'202506250059', N'HNMJ-25007-投标报价表-长沙四期工厂备份模具-钣金-B2', N'1089326', N'17F18354A 端板', N'17F18354A 端板', N'邮件', N'M250181', N'工程模', N'3', N'1', N'D+40', N'20', N'瑞利杰', N'7.1000', N'9.9000', N'-2.8000', NULL, N'量产处：青岛瑞利杰长沙工厂')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261764', N'9455', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261769', N'9456', N'202506260040', N'2288722', N'2288722', N'B04091385', N'压缩机支撑板', N'邮件转发：Re: 天池单系统免招标——瑞利杰', N'M250182', N'工程模', N'4', N'1', N'D+25', N'100', N'客户', N'14.6300', N'14.7000', N'-0.0700', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261878', N'9457', N'202506270057', N'914906', N'914906', N'16-10121709', N'Connecting profile SP-26', N'邮件', N'M250183', N'连续模', N'1', N'1', N'D+45', N'50', N'瑞利杰', N'1.0437', N'0.9814', N'0.0623', N'0.1219', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'261878', N'9458', N'202506270058', N'412914 ', N'412914 ', N'C3-10027929', N'Shock absober cover WM - 70WM76/86', N'邮件', N'M250184', N'连续模', N'1', N'1', N'D+45', N'50', N'瑞利杰', N'1.0437', N'0.9940', N'0.0497', N'0.1210', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'262233', N'9459', N'202507010122', N'1303727', N'1303727', N'底座连接支架\RSAG8.038.9291-02\ROH', N'底座连接支架', N'不开模具 只收取费用', N'M250185', N'连续模', N'1', N'1', N'不开模具 只收取费用', N'0', N'瑞利杰', N'9.9000', N'0.0000', N'9.9000', NULL, N'不开模具 ')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'263214', N'9460', N'202507140001', N'1422151', N'1422151', N'RSAG8.038.54271', N'内部壁挂支架', N'-', N'M250186', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'7.5000', N'7.1000', N'0.4000', N'0.4300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'263214', N'9461', N'202507140002', N'1422152', N'1422152', N'RSAG8.038.54272', N'内部壁挂支架', N'XBJ20250710006', N'M250187', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'7.5000', N'7.4000', N'0.1000', N'0.4500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'263672', N'9462', N'202507190001', N'XYJ-1125315', N'0030103678', N'DES01829710/A
580-976迭代', N'箱体 ', N'2025071485182', N'M250188', N'工程模', N'2', N'1', N'D+48', N'30', N'客户', N'44.0000', N'39.9000', N'4.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'263842', N'9463', N'202507210157', N'XYJ-1124091-B', N'0030103982', N'DES01225124/D
MS100-BZ578H', N'法兰盘 ', N'MJBG074411', N'M250189', N'连续模', N'1', N'1', N'D+37', N'0', N'客户', N'3.8000', N'3.2000', N'0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'265184', N'9464', N'202508060054', N'1424441', N'1424441', N'内部壁挂\RSAG8.038.56711\ROH
', N'内部壁挂', N'XBJ20250804017', N'系统生成', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'6.7000', N'6.6000', N'0.1000', N'0.4300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'265186', N'9465', N'202508060057', N'1424441', N'1424441', N'内部壁挂\RSAG8.038.56711\ROH
', N'内部壁挂', N'XBJ20250804017', N'M250190', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'6.7000', N'6.6000', N'0.1000', N'0.4300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'265309', N'9466', N'202508080003', N'1424079', N'1424079', N'RSAG8.038.56664\ROH', N'底座连接支架', N'XBJ20250804022', N'M250191', N'连续模', N'1', N'1', N'8月底', N'10', N'瑞利杰', N'18.0000', N'22.9000', N'-4.9000', N'2.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'266148', N'9467', N'202508180011', N'2506305', N'2506305', N'X04030790', N'内筒前盖', N'干衣机一体式项目内筒前盖新开模招标', N'M250192', N'工程模', N'4', N'1', N'D+25', N'100', N'待定', N'38.0000', N'30.2000', N'7.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'266339', N'9468', N'202508200010', N'XYJ-1125344', N'0020105124', N'DES01862285/A
BQ 49SBL10U-S', N'外壳后U型', N'2025080100090092', N'M250193', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'117.0000', N'97.6000', N'19.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'266339', N'9469', N'202508200012', N'XYJ-1125345', N'0020105485', N'DES01862284/A
HW80-BP14929AS 摩洛哥', N'外壳后U型', N'2025080400090093', N'M250194', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'116.0000', N'94.1000', N'21.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'266658', N'9470', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'266658', N'9471', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'266658', N'9472', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267024', N'9473', N'202508280030', N'XYJ-1125370 ', N'0020105298', N'DES01894522/A
XQGL120-MBDB697SU1', N'外壳后U型', N'2025082500090636', N'M250195', N'工程模', N'5', N'1', N'D+35', N'30', N'客户', N'126.0000', N'97.6000', N'28.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267024', N'9474', N'202508280031', N'XYJ-1125371 ', N'0020105298', N'DES01894510/A
XQGL120-MBDB697SU1', N'外壳后U型', N'2025082500090637', N'M250196', N'工程模', N'5', N'1', N'D+40', N'30', N'客户', N'126.0000', N'97.6000', N'28.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267024', N'9475', N'202508280032', N'XYJ-1125372', N'0020105298', N'DES01894520/A
XQGL120-MBDB697SU1', N'外壳后U型', N'2025082500090634', N'M250197', N'工程模', N'5', N'1', N'D+45', N'30', N'客户', N'126.0000', N'97.6000', N'28.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267147', N'9476', N'202508290046', N'XYJ-1125369', N'0030103678', N'DES01894299/A
580-976迭代', N'箱体', N'2025082200090618', N'M250198', N'工程模', N'2', N'1', N'D+48', N'30', N'客户', N'44.0000', N'39.9000', N'4.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267322', N'9477', N'202509010033', N'1405832', N'1405832', N'底座连接支架
RSAG8.038.51428-01\ROH', N'底座连接支架', N'-', N'M250199', N'连续模', N'1', N'1', N'D+1', N'0', N'瑞利杰', N'16.2000', N'0.0000', N'16.2000', NULL, N'不开模具')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267673', N'9478', N'202509040041', N'XYJ-1125392 ', N'0030104047', N'DES01908985/A
XQB130-BS57E', N'内桶料片 ', N'2025082800090787', N'M250200', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'31.1000', N'27.1000', N'4.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267673', N'9479', N'202509040042', N'XYJ-1125392 ', N'0030104037', N'DES01908987/A
XQB130-BS57E', N'法兰盘', N'2025082800090787', N'M250201', N'工程模', N'3', N'1', N'D+45', N'30', N'客户', N'14.5000', N'10.3000', N'4.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267754', N'9480', N'202509050037', N'XYJ-1125398', N'0020105808', N'DES01885359/A.001
XQG120-BSNEG89TWU1', N'搅拌叶1', N'2025082300090644 ', N'M250203', N'工程模', N'7', N'1', N'D+40', N'120', N'客户', N'49.0000', N'17.5000', N'31.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267754', N'9481', N'202509050038', N'XYJ-1125398', N'0020105807', N'DES01872516/A.001
XQG120-BSNEG89TWU1', N'搅拌叶2', N'2025082300090644 ', N'M250204', N'工程模', N'7', N'1', N'D+40', N'180', N'客户', N'48.0000', N'16.7000', N'31.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267768', N'9482', N'202509050045', N'加强件', N'914906', N'16-10101418
Connecting profile TD-76', N'加强件', N'邮件', N'M250202', N'连续模', N'1', N'1', N'D+30', N'0', N'瑞利杰', N'1.3928', N'1.0000', N'0.3928', N'0.2500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267794', N'9483', N'202509050189', N'XYJ-1125396 ', N'0180101058', N'DES01749288/A.001
BT 9N5BGX-S', N'前板', N'2025081400090363', N'M250205', N'工程模', N'7', N'1', N'D+50', N'65', N'客户', N'130.0000', N'93.6000', N'36.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267875', N'9484', N'202509060012', N'XYJ-1125407 ', N'0020105319', N'DES01894518/A
XQGL120-MBDB697SU1', N'后背盖板 ', N'2025082700090632', N'M250206', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'5.4000', N'5.3000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267875', N'9485', N'202509060013', N'XYJ-1125406', N'0020105319', N'DES01894511/A 
XQGL120-MBDB697SU1', N'后背盖板 ', N'2025082700090631', N'M250207', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'5.4000', N'5.3000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'267875', N'9486', N'202509060014', N'XYJ-1125405 ', N'0020105319', N'DES01894508/A 
XQGL120-MBDB697SU1', N'后背盖板 ', N'2025082700090630 ', N'M250208', N'工程模', N'2', N'1', N'D+40', N'30', N'客户', N'5.4000', N'5.3000', N'0.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'268039', N'9487', N'202509080124', N'XYJ-1125397', N'0020105796', N'DES01752056/A.00
BTD 412CBX10GU-S', N'前板', N'2025081500090397', N'M250209', N'工程模', N'7', N'1', N'D+50', N'65', N'客户', N'130.0000', N'93.6000', N'36.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'268175', N'9488', N'202509100052', N'XYJ-1125399', N'0180100788', N'DES01909077/A
GA100-STF582HU1', N'侧板', N'2025082900090799 ', N'M250210', N'工程模', N'4', N'1', N'D+45', N'30', N'客户', N'79.0000', N'85.0000', N'-6.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'268242', N'9489', N'202509100074', N'XYJ-1125418', N'0030103679', N'DES01869787/A
MS80-BZ286U1', N'箱体', N'2025080700090224', N'M250211', N'工程模', N'2', N'1', N'D+45', N'45', N'客户', N'44.0000', N'38.8000', N'5.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'268293', N'9490', N'202509110011', N'XYJ-1125433', N'0020104911', N'DES01909238/A
CE AB10LWTBHAU1', N'后背盖板', N'2025082900090839 ', N'M250212', N'连续模', N'1', N'1', N'D+65', N'30', N'客户', N'3.0000', N'3.3000', N'-0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'268293', N'9491', N'202509110012', N'XYJ-1125433', N'0020104906', N'DES01909240/A
CE AB10LWTBHAU1', N'外壳后U型 ', N'2025082900090839', N'M250213', N'工程模', N'5', N'1', N'D+65', N'30', N'客户', N'125.0000', N'106.3000', N'18.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'268785', N'9492', N'202509170004', N'XYJ-1125441 ', N'0180100806', N'DES01903033/A
EHGY100F376PLUSU1 ', N'前板', N'2025082700090684', N'M250214', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'64.5000', N'62.7000', N'1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'268785', N'9493', N'202509190002', N'XYJ-1125438 ', N'0180100813', N'DES01919187/A 
GA100-STF582HU1', N'通风口装饰板 ', N'2025090500090998', N'M250215', N'工程模', N'4', N'1', N'D+40', N'30', N'客户', N'5.4500', N'6.5000', N'-1.0500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'269093', N'9494', N'202509200010', N'干衣机内筒后盖', N'13196311', N'X04030791', N'内筒后盖', N'干衣机一体式前板项目内筒后盖招标', N'M250216', N'工程模', N'3', N'1', N'D+40', N'100', N'待定', N'42.0000', N'37.9000', N'4.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'269447', N'9495', N'202509240108', N'XYJ-1125463 ', N'0020105020', N'DES01935803/A
XQGL120-BLDV696SU1', N'前板', N'2025091700091302', N'M250217', N'工程模', N'7', N'1', N'D+60', N'30', N'客户', N'143.3000', N'108.1000', N'35.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'269447', N'9496', N'202509240109', N'XYJ-1125464 ', N'0020105038
0020105039', N'DES01935807/A
XQGL120-BLDV696SU1', N'外壳右侧板+外壳左侧板', N'2025091700091305', N'M250218', N'工程模', N'3', N'1', N'D+47', N'30', N'客户', N'77.5000', N'65.0000', N'12.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'269623', N'9497', N'202509270014', N'2025090300090912', N'0020104906', N'DES01917094/A 
XQG120-HSDE588TBU1', N'外壳后U型2', N'2025090300090912', N'M250219', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'125.0000', N'106.3000', N'18.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'269901', N'9498', N'202509290005', N'内筒前端盖', N'20122516', N'N2030000400', N'内筒前端盖', N'G200项目前盖新开模招标', N'M250220', N'工程模', N'4', N'1', N'D+40', N'100', N'待定', N'36.0000', N'30.4000', N'5.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'270014', N'9499', N'202509300026', N'XYJ-1125474', N'0020105862', N'DES01905591/A.001
XQG145-MABLEG98SU1', N'外壳右侧板', N'2025090400090982', N'M250221', N'工程模', N'5', N'1', N'D+45', N'130', N'客户', N'77.0000', N'64.0000', N'13.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'270014', N'9500', N'202509300027', N'XYJ-1125474', N'0020105861', N'DES01871860/A.001
XQG145-MABLEG98SU1', N'外壳左侧板 ', N'2025090400090982', N'M250222', N'工程模', N'3', N'1', N'D+45', N'130', N'客户', N'52.9500', N'39.7000', N'13.2500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'270099', N'9501', N'202509300280', N'XYJ-1125476', N'0180101017', N'DES01785766/A.003
GA120-BQT88TU1 ', N'滚筒后法兰', N'2025081300090244', N'M250223', N'工程模', N'3', N'1', N'D+45', N'120', N'客户', N'40.0000', N'34.9000', N'5.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271323', N'9502', NULL, N'290前盖上模
下模', N'290前盖上下模 ', N'290前盖上下模 ', N'290前盖上下模 ', N'290前盖上下模 ', N'系统生成', N'连续模', N'1', N'1', N'D+7', N'0', N'客户', N'6.7106', N'3.2700', N'3.4406', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271323', N'9503', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271505', N'9504', NULL, N'509箱体', N'新制模板5块', N'新制模板5块
DIE-A D E F G', N'DIE-A D E F G', N'-', N'L250001', N'连续模', N'1', N'1', N'D+12', N'0', N'客户', N'1.6357', N'1.6357', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271598', N'9505', N'202510100032', N'G1F项目', N'2513301', N'G1F00/R00.04.01.01-02', N'右端板', N'平度工厂-G1F项目开钣金模具招标', N'M250224', N'连续模', N'1', N'1', N'25.11.13', N'100', N'客户', N'2.9000', N'2.6000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271598', N'9506', N'202510100033', N'G1F项目', N'2513302', N'G1F00/R00.04.01.01-03', N'右端板', N'平度工厂-G1F项目开钣金模具招标', N'M250225', N'连续模', N'1', N'1', N'25.11.13', N'100', N'客户', N'5.5000', N'5.0000', N'0.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271598', N'9507', N'202510100034', N'G1F项目', N'2513304', N'G1F00/R00.04.01.01-04', N'右端板', N'平度工厂-G1F项目开钣金模具招标', N'M250226', N'连续模', N'1', N'1', N'25.11.13', N'100', N'客户', N'3.9000', N'3.6000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271598', N'9508', N'202510100035', N'G1F项目', N'2515563', N'G1F00/R00.01.01-01', N'挂墙板', N'平度工厂-G1F项目开钣金模具招标', N'M250227', N'工程模', N'5', N'1', N'25.11.13', N'100', N'客户', N'19.7000', N'17.6000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'271704', N'9509', N'202510110004', N'XYJ-1125484', N'0020104870', N'DES01917076/A
XQG100-HSDE588TBU1', N'外壳后U型1', N'2025090300090912', N'M250228', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'123.0000', N'102.2000', N'20.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'272584', N'9510', N'202510200069', N'XYJ-1125503 ', N'0020105040', N'DES01962861/A 
XQGL125-MBLDE697WU1', N'过滤器门盖 ', N'2025101000091740 ', N'M250229', N'工程模', N'3', N'1', N'D+40', N'30', N'客户', N'4.6000', N'3.5000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'272659', N'9511', N'202510210010', N'248672924967642496797246952724867492469529', N'2486729
2496764
2496797
2469527
2486749
2469529', N'珠光白短款璀璨logo
曜石灰短款海信logo
珠光白短款海信1ogo
曜石灰短款璀璨logo
珠光白长款璀璨1ogo
耀石灰长款璀璨1ogo', N'248672924967642496797246952724867492469529', N'邮件', N'L250001', N'连续模', N'1', N'1', N'D+1', N'0', N'瑞利杰', N'29.0000', N'0.0000', N'29.0000', N'2.2308', N'此提案无需加工只走流程 冲压件分摊此费用详见附件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273139', N'9512', N'202510250029', N'XYJ-1125515', N'0020105887', N'DES01846489/A.001 
XQG160-MHBLEU95U1', N'左侧板', N'2025101100091829', N'M250230', N'工程模', N'5', N'1', N'D+50', N'80', N'客户', N'70.0000', N'56.5000', N'13.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273139', N'9513', N'202510250030', N'XYJ-1125515', N'0020105891', N'DES01884969/A.001
XQG160-MHBLEU95U', N'前板', N'2025101100091829', N'M250231', N'工程模', N'8', N'1', N'D+50', N'80', N'客户', N'165.0000', N'129.9000', N'35.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273139', N'9514', N'202510250031', N'XYJ-1125515', N'0020105888', N'DES01828122/A.001 
XQG160-MHBLEU95U1 ', N'右侧板', N'2025101100091829', N'M250232', N'工程模', N'3', N'1', N'D+50', N'80', N'客户', N'47.0000', N'35.2000', N'11.8000', NULL, N'P4 P5 与00005887左侧板共用后两序，冲头快换')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273258', N'9515', N'202510280006', N'XYJ-1125514YD', N'0030103947', N'DES01956066/A.001
HWM80-H320BK CKD 印度', N'外壳', N'2025092900091599', N'M250233', N'工程模', N'2', N'1', N'D+52', N'70', N'客户', N'52.0000', N'38.9000', N'13.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273380', N'9516', N'202510290063', N'后面盖板', N'后面盖板', N'MAX7 惠普大盒子 注塑模具', N'后面盖板', N'邮件', N'M250234', N'连续模', N'1', N'1', N'D+35', N'0', N'瑞利杰', N'0.0000', N'7.5000', N'-7.5000', NULL, N'免费注塑模具 采购外发')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273380', N'9517', N'202510290062', N'前面盖板', N'前面盖板', N'MAX7惠普大盒子 注塑模具', N'前面盖板', N'邮件', N'M250235', N'连续模', N'1', N'1', N'D+35', N'0', N'瑞利杰', N'0.0000', N'7.5000', N'-7.5000', NULL, N'免费  注塑模具 采购外发')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273480', N'9518', N'202510300019', N'XYJ-1125517', N'0020105883', N'DES01828117/A.002 
XQG160-MHBLEU95U1', N'后护板', N'2025102400092285 ', N'M250236', N'工程模', N'5', N'1', N'D+50', N'80', N'待定', N'73.0000', N'63.5000', N'9.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273576', N'9519', N'202510310017', N'XYJ-1125520GEA', N'DES01938514', N'DES01938514/A 
GFW550SPNDG 美国', N'Nexus Front Panel
前板', N'2025091900091396', N'系统生成', N'工程模', N'10', N'1', N'D+70', N'500', N'客户', N'230.0000', N'174.8000', N'55.2000', NULL, N'美国GEA')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273586', N'9520', N'202510310036', N'XYJ-1125520GEA', N'DES01938514', N'DES01938514/A 
GFW550SPNDG 美国', N'Nexus Front Panel
前板', N'2025091900091396', N'系统生成', N'工程模', N'10', N'1', N'D+70', N'500', N'客户', N'230.0000', N'174.8000', N'55.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273601', N'9521', N'202510310048', N'XYJ-1125520GEA', N'DES01938514', N'DES01938514/A 
GFW550SPNDG 美国', N'Nexus Front Panel前板', N'2025091900091396', N'M250237', N'工程模', N'10', N'1', N'D+70', N'500', N'客户', N'230.0000', N'174.8000', N'55.2000', NULL, N'美国GEA')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273653', N'9522', N'202511010015', N'XYJ-1125521GEA', N'DES01938537', N'DES01938537/A
GFW550SPNDG 美国', N'PANEL TOP铁台面', N'2025100100091686/91397', N'M250238', N'工程模', N'8', N'1', N'D+70', N'450', N'客户', N'156.0000', N'118.6000', N'37.4000', NULL, N'美国GEA')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273653', N'9523', N'202511010016', N'XYJ-1125521GEA ', N'DES01958292', N'DES01958292/A
GFW550SPNDG 美国', N'PANEL TOP 30铁台面', N'2025100100091686/91397', N'M250239', N'工程模', N'8', N'1', N'D+70', N'450', N'客户', N'155.0000', N'118.6000', N'36.4000', NULL, N'美国GEA')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'273850', N'9524', N'202511040001', N'XYJ-1125523', N'0030103583', N'DES01995284/A
580扩容12KG', N'内桶料片 ', N'2025102900092427', N'M250240', N'工程模', N'2', N'1', N'D+43', N'30', N'客户', N'31.3000', N'26.1000', N'5.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'274160', N'9525', N'202511070061', N'20147787', N'20147787', N'N2030000914', N'铰链加强件', N'1i新外观冲压梁新开模招标', N'M250241', N'连续模', N'1', N'1', N'D+25', N'100', N'待定', N'6.5000', N'4.9000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'274269', N'9526', N'202511080097', N'XYJ-1125530YN', N'0030104178 ', N'DES01919181/A.002
HWM140-B2698B 越南CKD', N'箱体 ', N'2025102300092160 ', N'M250242', N'工程模', N'2', N'1', N'D+60', N'120', N'客户', N'52.0000', N'39.7000', N'12.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'274518', N'9527', N'202511130002', N'XYJ-1125535 ', N'0020105934', N'DES01909953/A.001
H1212-BSN/BTQ9STAU1(洗) ', N'铁台面板', N'2025110700092819 ', N'M250243', N'工程模', N'6', N'1', N'D+50', N'80', N'客户', N'58.0000', N'45.2000', N'12.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'274640', N'9528', N'202511150001', N'XYJ-1125538', N'0020105942', N'DES02020779/A.001
CE B12SWDUBWKU1', N'前板', N'2025110700092791', N'M250244', N'工程模', N'6', N'1', N'D+50', N'50', N'客户', N'87.5000', N'86.4000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'274640', N'9529', N'202511150002', N'XYJ-1125536', N'0030104166', N'DES01938200/A.002
JW-SP80A(W)', N'内桶料片 ', N'2025102900092470', N'M250245', N'工程模', N'2', N'1', N'D+43', N'60', N'客户', N'29.5000', N'25.9000', N'3.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'274641', N'9530', N'202511150005', N'XYJ-1125534', N'0030104037', N'DES02019890/A
HS190-B2698B 马来西亚', N'法兰盘', N'2025110600092732', N'M250246', N'工程模', N'3', N'1', N'D+40', N'30', N'客户', N'14.5000', N'10.3000', N'4.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275052', N'9531', N'202511210019', N'20147406', N'20147406', N'N2030000504
IMJ6370020008D2511000001-026', N'前板', N'美式干衣机冲压梁、前板钣金模具新开模招标', N'M250247', N'工程模', N'6', N'1', N'D+55', N'200', N'客户', N'130.0000', N'92.4000', N'37.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275052', N'9532', N'202511210020', N'20149630', N'20149630', N'N2030000879
IMJ6370020008D2511000001-028', N'铰链加强件', N'美式干衣机冲压梁、前板钣金模具新开模招标', N'M250248', N'连续模', N'1', N'1', N'D+35', N'200', N'客户', N'7.0000', N'17.1000', N'-10.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275053', N'9533', N'202511210018', N'12126641234248', N'1212664
1234248', N'金属支架\RSAG8.038.7191\中性\ROH', N'金属支架', N'邮件', N'M250254', N'连续模', N'1', N'1', N'D+10', N'0', N'客户', N'2.7000', N'1.2000', N'1.5000', NULL, N'不开新模  旧模翻新  阿特森旧模模号：19-03-13翻新后模具发越南量产')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275067', N'9534', N'202511210027', N'20148684', N'20148684', N'N2030000450', N'顶盖加强件', N'70L热泵项目加强件、后盖板钣金模具新开模', N'M250249', N'工程模', N'2', N'1', N'D+35', N'200', N'客户', N'15.0000', N'13.9000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275067', N'9535', N'202511210028', N'2014406520144064', N'20144065
20144064', N'N2030000749/N2030000748', N'左右上加强件', N'70L热泵项目加强件、后盖板钣金模具新开模', N'M250250', N'连续模', N'1', N'1', N'D+35', N'200', N'客户', N'15.0000', N'12.5000', N'2.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275067', N'9536', N'202511210029', N'20144063', N'20144063', N'N2030000747', N'左下加强件', N'70L热泵项目加强件、后盖板钣金模具新开模', N'M250251', N'工程模', N'3', N'1', N'D+35', N'200', N'客户', N'9.5000', N'8.5000', N'1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275067', N'9537', N'202511210030', N'20144062', N'20144062', N'N2030000746', N'右下加强件', N'70L热泵项目加强件、后盖板钣金模具新开模', N'M250252', N'工程模', N'3', N'1', N'D+35', N'200', N'客户', N'10.5000', N'9.8000', N'0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275067', N'9538', N'202511210031', N'20151186', N'20151186', N'N2030001046', N'后盖板', N'70L热泵项目加强件、后盖板钣金模具新开模', N'M250253', N'工程模', N'4', N'1', N'D+35', N'200', N'客户', N'18.0000', N'18.6000', N'-0.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275238', N'9539', NULL, NULL, NULL, NULL, NULL, NULL, N'系统生成', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275284', N'9540', N'202511250017', N'XYJ-1125548', N'0030101566', N'DES01995206/A
500-通用 ', N'箱体 ', N'2025102900092421', N'M250255', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'42.0000', N'39.2000', N'2.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275301', N'9541', N'202511250039', N'滚筒', N'12238100000103
P0000003274710,12238100000103', N'TD100-1618WMIDG-301042 ', N'103后盖', N'MZB25112401002', N'M250256', N'工程模', N'3', N'1', N'D+40', N'50', N'客户', N'37.5000', N'33.2000', N'4.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275401', N'9542', N'202511260023', N'XYJ-1125541AJ ', N'0020104761', N'DES01992844/A.001
HW90-B14367S8U1 EGY(CKD)', N'前板', N'2025102700092364', N'M250257', N'工程模', N'5', N'1', N'D+58', N'30', N'客户', N'75.0000', N'66.8000', N'8.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275403', N'9543', N'202511260025', N'XYJ-1125550', N'0030104177', N'DES01940067/A.00
XQB30-R37D', N'法兰盘', N'2025102800092399', N'M250258', N'连续模', N'2', N'1', N'D+43', N'150', N'客户', N'12.0000', N'8.0000', N'4.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275457', N'9544', N'202511270023', N'XYJ-1125552', N'0180101093', N'DES01964728/A.001
GA125-BQZ76A9U1', N'前板', N'2025111100092910', N'M250259', N'工程模', N'6', N'1', N'D+50', N'100', N'客户', N'87.8000', N'89.1000', N'-1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275466', N'9545', N'202511270029', N'XYJ-1125551', N'0030104194', N'DES01996529/A.001
XQS130-MBDEGV76A7', N'波轮', N'2025112100093529', N'M250260', N'工程模', N'7', N'1', N'D+55', N'485', N'客户', N'68.0000', N'52.5000', N'15.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275631', N'9546', N'202511290013', N'XYJGZ-1125368 ', N'0020105935', N'DES01969028/A
XQG160-MHBLEU95U', N'后背盖板', N'MJBG080810', N'M250261', N'工程模', N'3', N'1', N'D+40', N'0', N'客户', N'8.7000', N'5.7000', N'3.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275680', N'9547', N'202511290133', N'美式干衣机', N'20147228', N'N2030000506', N'内筒前盖', N'美式洗衣机内筒筒圈、前盖钣金模具新开模', N'M250262', N'工程模', N'4', N'1', N'D+50', N'200', N'客户', N'42.0000', N'32.8000', N'9.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275680', N'9548', N'202511290134', N'美式干衣机', N'20147229', N'N2030000507', N'筒圈', N'美式洗衣机内筒筒圈、前盖钣金模具新开模', N'M250263', N'工程模', N'2', N'1', N'D+50', N'200', N'客户', N'101.0000', N'69.1000', N'31.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275680', N'9549', N'202511290135', N'美式干衣机', N'20147227', N'N2030000505', N'内筒后盖', N'美式洗衣机内筒筒圈、前盖钣金模具新开模', N'M250264', N'工程模', N'3', N'1', N'D+50', N'200', N'客户', N'45.0000', N'38.3000', N'6.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275962', N'9550', N'202512030092', N'60L箱体', N'2312587', N'X04010516', N'60L箱体', N'邮件转发：大直径箱体钣金模具备模开模通知', N'M250265', N'工程模', N'4', N'1', N'D+50', N'100', N'客户', N'105.0000', N'90.0000', N'15.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'275996', N'9551', N'202512040006', N'XYJ-1125544 ', N'0020105914', N'DES01922607/A.001
HWB90-B14857U1 英国', N'铁台面板', N'2025111100093038', N'M250266', N'工程模', N'6', N'1', N'D+50', N'30', N'客户', N'52.0000', N'35.0000', N'17.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276007', N'9552', N'202512040009', N'XYJ-1125556 ', N'0020106017', N'DES01969199/A.001
XQG125-BSNEG76A9U1 ', N'过滤器门盖 ', N'2025112800093674', N'M250267', N'工程模', N'3', N'1', N'D+40', N'100', N'客户', N'5.0000', N'3.5000', N'1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276089', N'9553', N'202512050185', N'20162427', N'20162427', N'N2030001298V01\激光引擎内部料\原色\普通铝板', N'激光引擎结构物料', N'XBJ20251126009', N'M250268', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.0000', N'3.6000', N'0.4000', N'1.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9554', N'202512050002', N'激光项目', N'20150867', N'L支架A', N'L支架A', N'邮件', N'M250269', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.4000', N'4.4000', N'0.0000', N'7.8000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9555', N'202512050003', N'激光项目', N'20150896', N'底板', N'底板', N'邮件', N'M250270', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'16.0000', N'15.3000', N'0.7000', N'36.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9556', N'202512050004', N'激光项目', N'20150905', N'电机架', N'电机架', N'邮件', N'M250271', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'3.8000', N'3.6000', N'0.2000', N'1.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9557', N'202512050005', N'激光项目', N'20150870', N'盖板', N'盖板', N'邮件', N'M250272', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'12.6000', N'12.0000', N'0.6000', N'10.0700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9558', N'202512050006', N'激光项目', N'20150854', N'上板', N'上板', N'邮件', N'M250273', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'14.0000', N'14.0000', N'0.0000', N'11.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9559', N'202512050007', N'激光项目', N'20164687', N'小垫片', N'小垫片', N'邮件', N'M250274', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'1.7000', N'1.7000', N'0.0000', N'1.2000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9560', N'202512050008', N'激光项目', N'20150880', N'转接板', N'转接板', N'邮件', N'M250275', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'2.6000', N'2.6000', N'0.0000', N'1.4500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9561', N'202512050009', N'激光项目', N'20150877-1', N'连接板组件-连接板-1', N'连接板组件-连接板-1', N'邮件', N'M250276', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'3.8000', N'2.6000', N'1.2000', N'3.5400', N'组合件主件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276130', N'9562', N'202512050010', N'激光项目', N'20150877-2', N'连接板组件-感应板-2', N'连接板组件-感应板-2', N'邮件', N'M250277', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'1.1000', N'1.1000', N'0.0000', N'1.0600', N'组合件附件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9563', N'202512100025', N'2391012', N'2391012', N'X04010571', N'箱体', N'邮件', N'M250278', N'工程模', N'2', N'1', N'2026/1/17', N'200', N'客户', N'43.0000', N'54.0000', N'-11.0000', NULL, N'泰国项目 报价未税')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9564', N'202512100026', N'23866242386625', N'2386624
2386625', N'X04010562/X04010563', N'后搭角/后搭角', N'邮件', N'M250279', N'连续模', N'1', N'1', N'2026/1/17', N'200', N'客户', N'10.1000', N'13.0000', N'-2.9000', NULL, N'泰国项目 报价未税')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9565', N'202512100032', N'23866272386626', N'2386627
2386626', N'X04010564/X04010565', N'前搭角/前搭角', N'邮件', N'M250280', N'连续模', N'1', N'1', N'2026/1/17', N'200', N'客户', N'10.1000', N'13.0000', N'-2.9000', NULL, N'泰国项目 报价未税')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9566', N'202512100027', N'2386628', N'2386628', N'X04010566', N'上连板', N'邮件', N'M250281', N'连续模', N'1', N'1', N'2026/1/17', N'200', N'客户', N'19.1000', N'19.0000', N'0.1000', NULL, N'泰国项目 报价未税 ')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9567', N'202512100028', N'2386630', N'2386630', N'X04010567', N'下连板', N'邮件', N'M250282', N'连续模', N'1', N'1', N'2026/1/17', N'200', N'客户', N'18.5000', N'19.0000', N'-0.5000', NULL, N'泰国项目 报价未税')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9568', N'202512100029', N'23909302386640', N'2390930
2386640', N'X04030670/X04030673', N'不锈钢内桶（兼容高低桶）', N'邮件', N'M250283', N'连续模', N'1', N'1', N'2026/1/17', N'200', N'客户', N'31.6000', N'55.0000', N'-23.4000', NULL, N'泰国项目 报价未税 ')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9569', N'202512100030', N'2386648', N'2386648', N'X04030671', N'普通U型支架（钣金）', N'邮件', N'M250284', N'工程模', N'2', N'1', N'2026/1/17', N'200', N'客户', N'18.4000', N'14.0000', N'4.4000', NULL, N'泰国项目 报价未税')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276411', N'9570', N'202512100031', N'2386649', N'2386649', N'X04030672', N'变频U型支架（钣金）', N'邮件', N'M250285', N'工程模', N'2', N'1', N'2026/1/17', N'200', N'客户', N'22.5000', N'14.0000', N'8.5000', NULL, N'泰国项目 报价未税')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'276488', N'9571', N'202512110005', N'XYJ-1125561 ', N'0020106018', N'DES02036427/A.001
CE AB12SWVCTHKU1', N'前板', N'2025112900093703 ', N'M250286', N'工程模', N'8', N'1', N'D+55', N'30', N'客户', N'143.0000', N'115.9000', N'27.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'277862', N'9572', N'202512170041', N'20181540', N'20181540', N'冲压支架\N2030001649V01\原色\热镀锌\热镀锌钢板', N'冲压支架', N'XBJ20251209017', N'M250287', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'5.1000', N'2.1000', N'3.0000', N'0.3500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'277862', N'9573', N'202512170042', N'20182194', N'20182194', N'冲压支架\N2030001619V01\原色\热镀锌钢板', N'冲压支架', N'XBJ20251211019', N'M250288', N'工程模', N'3', N'1', N'D+25', N'10', N'瑞利杰', N'2.5000', N'2.8000', N'-0.3000', N'0.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'277933', N'9574', N'202512180052', N'20177767', N'20177767', N'N2030001569V01\黑', N'冲压外壳\盒', N'XBJ20251211013', N'M250289', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'79.0000', N'59.2000', N'19.8000', N'125.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278092', N'9575', N'202512200059', N'XYJ-1125569 ', N'0020106124', N'DES02098561/A.003 
CE B16SWVCURHHU1', N'外壳后U型', N'2025121600094429', N'M250290', N'工程模', N'5', N'1', N'D+55', N'100', N'客户', N'131.0000', N'108.8000', N'22.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278096', N'9576', N'202512200077', N'7D9U1-00005', N'7D9U1-00005', N'BRACKET DRIVE-PICKUP REAR', N'7D9U1-00005', N'邮件', N'M250291', N'连续模', N'1', N'1', N'D+35', N'10', N'客户', N'0.0000', N'1.1400', N'-1.1400', NULL, N'“0”代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278184', N'9577', N'202512220023', N'XYJ-1125572', N'0020106143', N'DES02096033/A.001
XQGL140-MBE799TWU1', N'后背盖板', N'2025121300094351', N'M250292', N'连续模', N'1', N'1', N'D+42', N'150', N'客户', N'2.9000', N'2.9000', N'0.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278184', N'9578', N'202512220024', N'XYJ-1125573', N'0020106016', N'DES02095990/A.002
XQGL140-MBE799TWU1', N'后护板', N'2025121700094455', N'M250293', N'工程模', N'5', N'1', N'D+42', N'150', N'客户', N'70.0000', N'59.6000', N'10.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278184', N'9579', N'202512220025', N'XYJ-1125574 ', N'0020106015', N'DES02096003/A.002
XQGL140-MBE799TWU', N'外壳右侧板', N'2025121700094455', N'M250294', N'工程模', N'5', N'1', N'D+42', N'150', N'客户', N'66.0000', N'55.8000', N'10.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278184', N'9580', N'202512220026', N'XYJ-1125575 ', N'0020106014', N'DES02096012/A.002
XQGL140-MBE799TWU1 ', N'外壳左侧板', N'2025121700094455', N'M250295', N'工程模', N'3', N'1', N'D+42', N'150', N'客户', N'42.0000', N'34.6000', N'7.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278391', N'9581', N'202512240001', N'XYJGZ-1125394 ', N'0020104805', N'DES02082485/A 
GWD 474SB7-S', N'后背盖板', N'MJBG081349', N'M250296', N'连续模', N'1', N'1', N'D+40', N'0', N'客户', N'2.2000', N'2.9000', N'-0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278393', N'9582', N'202512240003', N'XYJ-1125577 ', N'0020106019', N'DES02096132/A.001 2
XQG200-MHBLEU99U1 ', N'前板', N'2025121800094512', N'M250297', N'工程模', N'8', N'1', N'D+50', N'100', N'客户', N'226.0000', N'184.5000', N'41.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278393', N'9583', N'202512240004', N'XYJ-1125576', N'0030101566', N'DES02099642/A
XQBL80-M628 ', N'箱体', N'2025121900094418', N'M250298', N'工程模', N'2', N'1', N'D+50', N'30', N'客户', N'42.0000', N'39.2000', N'2.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278523', N'9584', N'202512250179', N'20149628', N'20149628', N'N2030000876V01', N'冲压梁', N'美式洗衣机冲压梁、加强件钣金模具新开模', N'M250299', N'工程模', N'5', N'1', N'D+35', N'200', N'客户', N'17.5000', N'15.2000', N'2.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278750', N'9585', N'202512290003', N'XYJ-1125585', N'0030104209', N'DES01916538/A.002 
XQS100-BDET656', N'箱体', N'2025122000094575', N'M250300', N'工程模', N'2', N'1', N'D+35', N'200', N'客户', N'53.0000', N'40.6000', N'12.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278750', N'9586', N'202512290006', N'XYJ-1125586', N'0020106059', N'DES02095452/A.001
XQG200-MHBLEU99U1 ', N'外壳左侧板 ', N'2025122300094604', N'M250301', N'工程模', N'5', N'1', N'D+35', N'100', N'客户', N'95.0000', N'70.5000', N'24.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'278750', N'9587', N'202512290007', N'XYJ-1125587', N'0020106060', N'DES02095450/A.001 
XQG200-MHBLEU99U1 ', N'外壳右侧板', N'2025122300094604', N'M250302', N'工程模', N'3', N'1', N'D+35', N'100', N'客户', N'60.0000', N'43.6000', N'16.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279071', N'9588', N'202512310069', N'XYJ-1125596', N'0180100806', N'DES02112020/A
GA100-BQT87AU1', N'前板', N'2025122500094696 ', N'M260001', N'工程模', N'5', N'1', N'D+60', N'30', N'客户', N'64.5000', N'62.7000', N'1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279101', N'9589', N'202601030002', N'XYJ-1125598 ', N'0030104178', N'DES02112711/A 
HWM140-B2698B 越南CKD', N'箱体 ', N'2025122900094703', N'M260002', N'工程模', N'2', N'1', N'D+50', N'100', N'客户', N'47.0000', N'39.7000', N'7.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279101', N'9590', N'202601030003', N'XYJ-1125605', N'0020106077', N'DES02095447/A.001
XQG200-MHBLEU99U1', N'后护板', N'2025122500094722', N'M260003', N'工程模', N'5', N'1', N'D+30', N'100', N'客户', N'117.0000', N'91.1000', N'25.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279268', N'9591', N'202601040095', N'20183363', N'20183363', N'冲压支架\N2030001648V01\热镀锌钢板
', N'冲压支架', N'XBJ20251229009', N'M260004', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.0000', N'3.2000', N'0.8000', N'0.9000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9592', N'202601060003', N'20193541', N'20193541', N'冲压支架\N2030001803V01\黑\冷轧钢板
', N'冲压支架', N'XBJ20251229017', N'M260005', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'5.1000', N'3.9000', N'1.2000', N'3.1800', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9593', N'202601060004', N'20185211', N'20185211', N'冲压支架\N2030001669V01\黑\电泳+喷涂\冷轧钢板', N'冲压支架', N'XBJ20251231002', N'M260006', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'9.0000', N'6.7000', N'2.3000', N'3.5500', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9594', N'202601060005', N'20181560', N'20181560', N'冲压支架\N2030001624V01\原色\电镀锌钢板', N'冲压支架', N'XBJ20251229027', N'M260007', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'3.6000', N'1.6000', N'2.0000', N'1.0300', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9595', N'202601060006', N'20181555', N'20181555', N'冲压支架\N2030001626V01\原色\电镀锌钢板', N'冲压支架', N'XBJ20251229027', N'M260008', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'4.5000', N'2.0000', N'2.5000', N'0.9900', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9596', N'202601060007', N'20181509', N'20181509', N'冲压支架\N2030001627V01\原色\普通铝板', N'冲压支架', N'XBJ20251229027', N'M260009', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'6.0000', N'2.7000', N'3.3000', N'3.4200', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9597', N'202601060008', N'20181545', N'20181545', N'冲压支架\N2030001628V01\原色\不锈钢板', N'冲压支架', N'XBJ20251229027', N'M260010', N'连续模', N'1', N'1', N'D+25', N'10', N'瑞利杰', N'5.8000', N'2.6000', N'3.2000', N'0.7700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9598', N'202601060009', N'20181570', N'20181570', N'冲压支架\N2030001629V01\原色\普通铝板', N'冲压支架', N'XBJ20251229027', N'M260011', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'6.0000', N'2.7000', N'3.3000', N'2.7000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279425', N'9599', N'202601060010', N'20193542', N'20193542', N'冲压支架\N2030001794V01\黑\电泳+喷涂\冷轧钢板', N'冲压支架', N'XBJ20251231002', N'M260012', N'工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'6.4000', N'4.8000', N'1.6000', N'5.0400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279447', N'9600', N'202601060018', N'前封门', N'MINNI-QFM1O6', N'MINNI-QFM1O6', N'前封门', N'邮件', N'M260013', N'工程模', N'6', N'1', N'2026/02/9', N'600', N'客户', N'115.0000', N'68.9000', N'46.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279449', N'9601', N'202601060128', N'XYJ-1126001 ', N'0030104178', N'DES02116772/A
XQS100-BDET656', N'箱体', N'2025122900094824 ', N'M260014', N'工程模', N'2', N'1', N'D+50', N'180', N'客户', N'47.0000', N'39.7000', N'7.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279449', N'9602', N'202601060129', N'XYJ-1126001 ', N'0030104209', N'DES02055920/A.001
CS AA22SWTRHEU1', N'箱体', N'2025122800094783', N'M260015', N'工程模', N'2', N'1', N'D+55', N'30', N'客户', N'46.0000', N'38.1000', N'7.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279450', N'9603', N'202601060131', N'XYJ-1125597 ', N'0020106040', N'DES02055920/A.001
CS AA22SWTRHEU1', N'铁台面板', N'2025122800094783', N'M260016', N'工程模', N'6', N'1', N'D+50', N'120', N'客户', N'69.0000', N'50.8000', N'18.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279489', N'9604', N'202601060165', N'XYJ-1126002', N'0020106020', N'DES02115724/A.001 
XQGL125-MHBE795WU1', N'外壳左侧板 ', N'2025122900094804', N'M260017', N'工程模', N'3', N'1', N'D+45', N'60', N'客户', N'42.0000', N'34.2000', N'7.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279489', N'9605', N'202601060163', N'XYJ-1126002', N'0020106021', N'DES02115722/A.001
XQGL125-MHBE795WU1 ', N'外壳右侧板', N'2025122900094804', N'M260018', N'工程模', N'5', N'1', N'D+45', N'60', N'客户', N'60.0000', N'55.0000', N'5.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279572', N'9606', N'202601080003', N'20177767', N'20177767', N'冲压外壳\盒\N2030001569V01\黑
', N'冲压外壳', N'XBJ20251211013', N'M260019', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'95.0000', N'59.2000', N'35.8000', N'115.7400', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279612', N'9607', N'202601080044', N'20197852', N'20197852', N'冲压支架\N2030001897V01\热镀锌钢板
', N'冲压支架', N'XBJ20260106010', N'M260019', N'工程模', N'3', N'1', N'D+25', N'10', N'瑞利杰', N'6.8000', N'3.7000', N'3.1000', N'0.8700', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279697', N'9608', N'202601090014', N'XYJ-1126008 ', N'0020106155', N'DES02047131/A.001
CS AA22SWTRHEU1', N'前板 ', N'2025123000094800', N'M260020', N'工程模', N'7', N'1', N'D+55', N'120', N'客户', N'186.0000', N'183.6000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279786', N'9609', N'202601100107', N'XYJ-1126009', N'0020105109', N'DES02125167/A
XQG100-PBLEU78A7U1 ', N'前板', N'2026010400094917', N'M260021', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'71.2000', N'70.8000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'279786', N'9610', N'202601100108', N'XYJ-1126010 ', N'0020105109', N'DES02126252/A
XQG100-PBLEU78A7U1 ', N'前板', N'2026010500094941', N'M260022', N'工程模', N'5', N'1', N'D+55', N'30', N'客户', N'71.2000', N'70.8000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'280187', N'9611', N'202601150019', N'XYJ-1126016', N'0030104178', N'DES02145246/A
HWM140-B2698B 越南CKD', N'箱体1', N'2026010900095128', N'M260023', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'46.2000', N'39.7000', N'6.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'280187', N'9612', N'202601150020', N'XYJ-1126017', N'0030104209', N'DES02145249/A
XQB110-BA26X1', N'箱体2', N'2026010900095128', N'M260024', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'46.0000', N'38.1000', N'7.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'280241', N'9613', N'202601160002', N'XYJ-1126018', N'0020104761', N'DES02147529/A
EG100HBD176L', N'前板', N'2026011300095174', N'M260025', N'工程模', N'5', N'1', N'D+50', N'30', N'客户', N'70.0000', N'65.8000', N'4.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'280325', N'9614', N'202601170006', N'XYJ-1126019', N'0020105040', N'DES02145758/A
XQGL120-L733NW', N'过滤器门盖', N'2026011200095142', N'M260026', N'工程模', N'3', N'1', N'D+35', N'30', N'客户', N'4.6000', N'3.5000', N'1.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'280326', N'9615', N'202601170008', N'20181146', N'20181146', N'冲压支架\N2030001601V01\原色\热镀锌钢板', N'冲压支架', N'XBJ20251224001', N'M260027', N'连续模+工程模', N'2', N'1', N'D+25', N'10', N'瑞利杰', N'6.0000', N'5.5000', N'0.5000', N'4.1000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'282418', N'9616', N'202601190029', N'20151178', N'20151178', N'N2030001036', N'防火罩', N'580项目防火罩钣金模具新开模', N'M260028', N'工程模', N'3', N'1', N'D+30', N'100', N'待定', N'6.8000', N'3.7000', N'3.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'283533', N'9617', N'202601200024', N'XYJ-1126024', N'0020105935A', N'DES02149595/A.002 
XQG200-MHBLEU99U1 ', N'后背盖板 ', N'2026011400095208', N'M260029', N'连续模', N'1', N'1', N'D+30', N'100', N'客户', N'3.3000', N'2.4000', N'0.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284351', N'9618', N'202601300010', N'20214956', N'20214956', N'N2030002226', N'顶盖', N'54L嵌入式顶盖、前上加强件、固定板钣金模具新开模', N'M260033', N'工程模', N'4', N'1', N'2026/03/15', N'100', N'客户', N'26.5000', N'19.6000', N'6.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284351', N'9619', N'202601300011', N'20214959', N'20214959', N'N2030002233', N'前上加强件', N'54L嵌入式顶盖、前上加强件、固定板钣金模具新开模', N'M260034', N'工程模', N'4', N'1', N'2026/03/15', N'100', N'客户', N'11.3000', N'8.9000', N'2.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284351', N'9620', N'202601300012', N'20214958', N'20214958', N'N2030002229', N'冲压固定板', N'54L嵌入式顶盖、前上加强件、固定板钣金模具新开模', N'M260035', N'连续模', N'1', N'1', N'2026/03/15', N'100', N'客户', N'7.0000', N'5.7000', N'1.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284351', N'9621', N'202601300013', N'20214957', N'20214957', N'N2030002228', N'冲压固定板', N'54L嵌入式前板、固定板钣金模具新开模', N'M260036', N'连续模', N'1', N'1', N'2026/03/15', N'100', N'客户', N'5.0000', N'4.6000', N'0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284351', N'9622', N'202601300014', N'20214960', N'20214960', N'N2030001943', N'前板', N'54L嵌入式前板、固定板钣金模具新开模', N'M260037', N'工程模', N'8', N'1', N'2026/03/15', N'100', N'客户', N'137.0000', N'114.2000', N'22.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284370', N'9623', N'202601300030', N'KM25 波轮项目', N'X41020035', N'X41020035', N'桶身', N'邮件', N'M260038', N'连续模', N'1', N'1', N'2026/03/25', N'0', N'客户', N'63.0000', N'36.2000', N'26.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284576', N'9624', N'202601310012', N'铆接机', N'铆接机', N'5656 - N.O Front Panel TOX Machıne', N'铆接机', N'邮件', N'M260030', N'连续模', N'1', N'1', N'2026/06/01', N'0', N'客户', N'6.5000', N'5.0000', N'1.5000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284576', N'9625', N'202601310013', N'前板', N'70092509', N'5648&5649&5650&5651 - Front Panel Better', N'Front Panel Better', N'邮件', N'M260031', N'工程模', N'4', N'1', N'2026/06/01', N'0', N'客户', N'27.5000', N'22.6400', N'4.8600', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284576', N'9626', N'202601310011', N'前板', N'70093160', N'5652&5653&5654&5655 - Front Panel X Seri', N'Front Panel X Seri', N'邮件', N'M260032', N'工程模', N'4', N'1', N'2026/06/01', N'0', N'客户', N'28.0000', N'22.6400', N'5.3600', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'284993', N'9627', N'202602060031', N'XYJ-1126041', N'0020106043', N'DES02044336/A.001 
CS HB14LWETLEU', N'前板', N'2026013100095664', N'M260039', N'工程模', N'7', N'1', N'D+50', N'160', N'客户', N'181.0000', N'154.3000', N'26.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'286044', N'10627', N'202602070066', N'XYJ-1126046', N'0020106329', N'DES02132675/A.002
XQG40-ZPBED7AU1', N'前板', N'2026020400095854 ', N'M260040', N'工程模', N'7', N'1', N'D+43', N'200', N'客户', N'108.0000', N'91.6000', N'16.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'286094', N'10628', N'202602070092', N'MAX-7 顶盖', N'MAX-7 顶盖', N'MAX-7 顶盖', N'惠普大盒子', N'邮件', N'M260041', N'连续模', N'1', N'1', N'D+15', N'0', N'瑞利杰', N'0.0000', N'4.6000', N'-4.6000', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'286539', N'10629', N'202602120004', N'XYJ-1126053', N'0180101138', N'DES02114725/A.001
HGDI 8N2BXC-80', N'前板', N'2026012900095561', N'M260042', N'工程模', N'6', N'1', N'D+46', N'80', N'客户', N'92.0000', N'78.9000', N'13.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'286885', N'10630', N'202602240006', N'2341650', N'2341650', N'X04030606', N'凹模镶件 1500件肩型二阶冲头1500件', N'滚筒内筒模具脱水孔冲头凹模钣金模具修模', N'L260001', N'连续模', N'1', N'1', N'D+30', N'0', N'客户', N'15.5000', N'13.7230', N'1.7770', NULL, N'凹模镶件 1500件肩型二阶冲头1500件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287009', N'10631', N'202602250027', N'20238609', N'20238609', N'N2030002636V01\D01', N'铰链固定加强件', N'干衣机门铰链加强件新开模招标', N'M260043', N'连续模', N'1', N'1', N'D+35', N'100', N'客户', N'6.5000', N'4.4000', N'2.1000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287055', N'10632', N'202602260011', N'XYJ-1126076', N'0030103583', N'DES02184639/A
HWM120-316S6 泰国', N'内桶料片', N'2026020900095975', N'M260044', N'工程模', N'2', N'1', N'D+40', N'30', N'客户', N'30.5000', N'26.1000', N'4.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287055', N'10633', N'202602260012', N'XYJ-1126075', N'0030103583', N'EB120B22Pro2', N'内桶料片', N'2026020900095978', N'M260045', N'工程模', N'2', N'1', N'D+40', N'30', N'客户', N'30.5000', N'26.1000', N'4.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287348', N'10634', N'202603020063', N'3i ', N'2021745', N'X04030369', N'内筒前盖', N'印度散件项目第五组招标钣金', N'M260046', N'工程模', N'4', N'1', N'D+40', N'0', N'客户', N'37.0000', N'30.2000', N'6.8000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287348', N'10635', N'202603020064', N'1i&3i', N'1913801', N'X04030019', N'内筒后盖', N'印度散件项目第五组招标钣金', N'M260047', N'工程模', N'3', N'1', N'D+40', N'0', N'客户', N'49.0000', N'34.4000', N'14.6000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287348', N'10636', N'202603020065', N'1i&3i', N'2145437', N'X04030436', N'内筒圈', N'印度散件项目第五组招标钣金', N'M260048', N'连续模', N'1', N'1', N'D+40', N'0', N'客户', N'81.0000', N'35.0000', N'46.0000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287348', N'10637', N'202603020071', N'54L', N'2236780
2236785', N'X04010478
X04010479', N'左/右上加强件', N'印度散件项目第四组招标钣金', N'M260049', N'连续模', N'1', N'1', N'D+40', N'0', N'客户', N'23.0000', N'11.2000', N'11.8000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287348', N'10638', N'202603020066', N'54L ', N'2145433
2145434', N'X04010429
X04010430', N'左/右下加强件', N'印度散件项目第四组招标钣金', N'M260050', N'连续模', N'1', N'1', N'D+40', N'0', N'客户', N'22.0000', N'21.5000', N'0.5000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287348', N'10639', N'202603020069', N'1i&3i&M2', N'2145435', N'X04010431', N'前下加强件', N'印度散件项目第四组招标钣金', N'M260051', N'连续模', N'1', N'1', N'D+40', N'0', N'客户', N'28.0000', N'17.1000', N'10.9000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287348', N'10640', N'202603020068', N'1i&3i&M2', N'2021695', N'X04010378', N'前上加强件', N'印度散件项目第四组招标钣金', N'M260052', N'连续模', N'1', N'1', N'D+40', N'0', N'客户', N'17.0000', N'15.3000', N'1.7000', NULL, N'“0”代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287687', N'10641', N'202603060004', N'XYJ-1126098', N'0030104201', N'DES02163643/A.001
XQS100-BDET656', N'内桶料片 ', N'2026022700096171', N'M260053', N'工程模', N'2', N'1', N'D+40', N'30', N'客户', N'30.0000', N'26.1000', N'3.9000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287787', N'10642', N'202603070008', N'TOP IN后盖板', N'F41090040', N'TOP IN后盖板', N'TOP IN后盖板', N'邮件', N'M260060', N'工程模', N'3', N'1', N'D+45', N'200', N'客户', N'0.0000', N'28.9000', N'-28.9000', NULL, N'"0"代表价格待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287798', N'10643', N'202603070025', N'底脚支撑板', N'底脚支撑板', N'底脚支撑板', N'底脚支撑板', N'自制', N'M260054', N'工程模', N'3', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.5000', N'-1.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287798', N'10644', N'202603070026', N'底板附件', N'底板附件', N'底板附件', N'底板附件', N'自制', N'M260055', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.0000', N'-1.0000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287798', N'10645', N'202603070027', N'合页组件钣金1', N'合页组件钣金1', N'合页组件钣金1', N'合页组件钣金1', N'自制', N'M260056', N'工程模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.2000', N'-1.2000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287798', N'10646', N'202603070028', N'合页组件钣金2', N'合页组件钣金2', N'合页组件钣金2', N'合页组件钣金2', N'自制', N'M260057', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'0.7000', N'-0.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287798', N'10647', N'202603070029', N'磁吸铁片', N'磁吸铁片', N'磁吸铁片', N'磁吸铁片', N'自制', N'M260058', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'0.4000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'287798', N'10648', N'202603070030', N'下挡片', N'下挡片', N'下挡片', N'下挡片', N'自制', N'M260059', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'0.4000', N'-0.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288031', N'10649', N'202603110141', N'XYJ-1126109', N'0030101935', N'DES02202031/A.001
XQBL65-M20DQ', N'箱体', N'2026022600096219', N'M260061', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'40.0000', N'36.3000', N'3.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288137', N'10650', N'202603130008', N'566D洗碗机', N'837020036600', N'防水罩', N'防水罩', N'邮件', N'M260062', N'连续模', N'1', N'1', N'D+40', N'0', N'瑞利杰', N'9.5000', N'7.0000', N'2.5000', N'1.6700', N'模具费均摊数量10万件')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288207', N'10651', N'202603140002', N'2490542', N'2490542', N'X04020470', N'前板', N'微信', N'M260063', N'工程模', N'6', N'1', N'D+45', N'100', N'客户', N'90.0000', N'77.7000', N'12.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288209', N'10652', N'202603130046', N'上盖', N'上盖', N'上盖', N'惠普大盒子 MAX-7 上盖', N'自制', N'M260064', N'工程模', N'3', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'4.0000', N'-4.0000', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288209', N'10653', N'202603130044', N'上盖横梁', N'上盖横梁', N'上盖横梁', N'惠普大盒子 MAX-7 上盖横梁', N'自制', N'M260065', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'2.5000', N'-2.5000', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288209', N'10654', N'202603130047', N'左侧板', N'左侧板', N'左侧板', N'惠普大盒子 MAX-7 左侧板', N'自制', N'M260066', N'工程模', N'3', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.2500', N'-1.2500', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288209', N'10655', N'202603130048', N'右侧板', N'右侧板', N'右侧板', N'惠普大盒子 MAX-7 右侧板', N'自制', N'M260067', N'工程模', N'3', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.2500', N'-1.2500', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288209', N'10656', N'202603130049', N'底板', N'底板', N'底板', N'惠普大盒子 MAX-7 底板', N'自制', N'M260068', N'工程模', N'3', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'4.0000', N'-4.0000', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288209', N'10657', N'202603130050', N'底板横梁', N'底板横梁', N'底板横梁', N'惠普大盒子 MAX-7 底板横梁', N'自制', N'M260069', N'工程模', N'2', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'2.0000', N'-2.0000', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288209', N'10658', N'202603130051', N'合页组件钣金3', N'合页组件钣金3', N'合页组件钣金3', N'惠普大盒子 MAX-7 合页组件钣金3', N'自制', N'M260070', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.2000', N'-1.2000', NULL, N'内部钣金件生产使用')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288629', N'10659', N'202603180088', N'20147787', N'20147787', N'N2030000914', N'铰链加强件', N'邮件', N'M260077', N'连续模', N'1', N'1', N'D+25', N'100', N'瑞利杰', N'6.5000', N'4.9000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288676', N'10660', N'202603190001', N'XYJ-1126118YN', N'0030104222', N'DES02164006/A.001
AWM12-B2158L(B) 越南CKD', N'CABINET', N'2026020400095812', N'M260078', N'工程模', N'2', N'1', N'D+45', N'30', N'客户', N'51.0000', N'39.5000', N'11.5000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288807', N'10661', N'202603200005', N'20199399', N'20199399', N'N2030001913V01', N'冲压支架', N'XBJ20260309017', N'M260071', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'9.5000', N'9.5000', N'0.0000', N'22.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288807', N'10662', N'202603200006', N'20199424', N'20199424', N'N2030001914V01', N'冲压支架', N'XBJ20260309017', N'M260072', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'7.7000', N'7.7000', N'0.0000', N'16.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288807', N'10663', N'202603200007', N'20199436', N'20199436', N'N2030001916V01', N'冲压支架', N'XBJ20260309017', N'M260073', N'工程模', N'7', N'1', N'D+25', N'10', N'瑞利杰', N'9.0000', N'9.0000', N'0.0000', N'15.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288807', N'10664', N'202603200008', N'20199431', N'20199431', N'N2030001917V01', N'冲压支架', N'XBJ20260309017', N'M260074', N'工程模', N'5', N'1', N'D+25', N'10', N'瑞利杰', N'7.1000', N'7.1000', N'0.0000', N'13.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288807', N'10665', N'202603200009', N'20199432', N'20199432', N'N2030001919V01', N'冲压支架', N'XBJ20260309017', N'M260075', N'工程模', N'3', N'1', N'D+25', N'10', N'瑞利杰', N'3.2000', N'3.1000', N'0.1000', N'9.0000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288807', N'10666', N'202603200010', N'20199401', N'20199401', N'N2030001905V01', N'冲压支架', N'XBJ20260309017', N'M260076', N'工程模', N'4', N'1', N'D+25', N'10', N'瑞利杰', N'3.5000', N'3.4000', N'0.1000', N'13.5000', NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288832', N'10667', N'202603200021', N'XYJ-1126127', N'0020105984', N'DES02226986/A 
XQGL120-ABD786DWU1', N'内筒前法兰', N'2026031400096602', N'M260079', N'工程模', N'4', N'1', N'D+40', N'30', N'客户', N'27.5000', N'25.9000', N'1.6000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288873', N'10668', N'202603200093', N'底板支撑1', N'底板支撑1', N'底板支撑1', N'惠普大盒子 MAX-7 底板支撑1', N'自制', N'M260080', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.8000', N'-1.8000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'288873', N'10669', N'202603200094', N'底板支撑2', N'底板支撑2', N'底板支撑2', N'惠普大盒子 MAX-7 底板支撑2', N'自制', N'M260081', N'连续模', N'1', N'1', N'D+25', N'0', N'瑞利杰', N'0.0000', N'1.7000', N'-1.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'289350', N'10670', N'202603250075', N'XYJ-1126146', N'0020106143', N'DES02226997/A
XQGL120-ABD786DWU1', N'后背盖板', N'2026031300096606', N'M260082', N'连续模', N'1', N'1', N'D+30', N'30', N'客户', N'2.7500', N'2.9000', N'-0.1500', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'289607', N'10671', N'202603280003', N'XYJ-1126160', N'0020106350', N'DES02217511/A.001
H1623-MBLNE/QT99TU1', N'铁台面板 ', N'2026032500096836', N'M260083', N'工程模', N'5', N'1', N'D+42', N'150', N'客户', N'51.5000', N'38.1000', N'13.4000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'289670', N'10672', N'202603280081', N'2172102', N'2172102', N'X04010443', N'侧板', N'干衣机后背板三、四序、侧板三序钣金模具备模招标', N'M260084', N'连续模', N'1', N'1', N'D+40', N'50', N'客户', N'10.0000', N'7.3000', N'2.7000', NULL, N'新开P4')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'289670', N'10673', N'202603280082', N'2174433', N'2174433', N'X04020406', N'后背板', N'干衣机后背板三、四序、侧板三序钣金模具备模招标', N'M260085', N'工程模', N'2', N'1', N'D+40', N'50', N'客户', N'21.8000', N'17.3000', N'4.5000', NULL, N'新开 P3 P4')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'291170', N'10674', N'202604030001', N'XYJ-1126172', N'0020103110C', N'DES02243705/A.001
XQG100-SE6ED1U1', N'内筒前法兰', N'2026032600096844 ', N'M260087', N'工程模', N'4', N'1', N'D+40', N'30', N'客户', N'27.7000', N'27.4000', N'0.3000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'291256', N'10675', N'202604030086', N'前门板', N'F41120070', N'F41120070', N'前门板', N'-', N'M260086', N'工程模', N'4', N'1', N'2026/05/20', N'0', N'客户', N'49.0000', N'36.9000', N'12.1000', NULL, N'"0"代表待定')
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'291474', N'10676', N'202604070106', N'前板', N'X04020342', N'X04020342', N'前板', N'邮件', N'系统生成', N'工程模', N'6', N'1', N'D+35', N'200', N'瑞利杰', N'108.6000', N'82.9000', N'25.7000', NULL, NULL)
GO

INSERT INTO [dbo].[mj_kmtz_t] ([taskid], [itemid], [tupian], [jx], [wl_no], [wl_ms], [prd_name], [zb_no], [mj_no], [gc_lx], [gc_sl], [qz], [jiaoqi], [yj_sl], [lcc], [amt_1], [amt_2], [amt_3], [cyj_up], [beizhu]) VALUES (N'291474', N'10677', N'202604070107', N'前板', N'X04020316', N'X04020316', N'前板', N'邮件', N'系统生成', N'工程模', N'6', N'1', N'D+35', N'200', N'瑞利杰', N'102.6000', N'84.1000', N'18.5000', NULL, NULL)
GO

SET IDENTITY_INSERT [dbo].[mj_kmtz_t] OFF
GO


-- ----------------------------
-- Auto increment value for mj_kmtz_t
-- ----------------------------
DBCC CHECKIDENT ('[dbo].[mj_kmtz_t]', RESEED, 10677)
GO


-- ----------------------------
-- Primary Key structure for table mj_kmtz_t
-- ----------------------------
ALTER TABLE [dbo].[mj_kmtz_t] ADD CONSTRAINT [PK_mj_kmtz_t] PRIMARY KEY CLUSTERED ([itemid])
WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON)  
ON [PRIMARY]
GO

