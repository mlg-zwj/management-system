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

 Date: 07/04/2026 14:14:44
*/


-- ----------------------------
-- Table structure for mj_kmtz_t2
-- ----------------------------
IF EXISTS (SELECT * FROM sys.all_objects WHERE object_id = OBJECT_ID(N'[dbo].[mj_kmtz_t2]') AND type IN ('U'))
	DROP TABLE [dbo].[mj_kmtz_t2]
GO

CREATE TABLE [dbo].[mj_kmtz_t2] (
  [taskid] int  NOT NULL,
  [itemid] int  IDENTITY(1,1) NOT NULL,
  [sb_tupian] nvarchar(max) COLLATE Chinese_PRC_CI_AS  NULL,
  [sb_nr] nvarchar(100) COLLATE Chinese_PRC_CI_AS  NULL,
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

ALTER TABLE [dbo].[mj_kmtz_t2] SET (LOCK_ESCALATION = TABLE)
GO


-- ----------------------------
-- Records of mj_kmtz_t2
-- ----------------------------
SET IDENTITY_INSERT [dbo].[mj_kmtz_t2] ON
GO

SET IDENTITY_INSERT [dbo].[mj_kmtz_t2] OFF
GO


-- ----------------------------
-- Auto increment value for mj_kmtz_t2
-- ----------------------------
DBCC CHECKIDENT ('[dbo].[mj_kmtz_t2]', RESEED, 1)
GO


-- ----------------------------
-- Primary Key structure for table mj_kmtz_t2
-- ----------------------------
ALTER TABLE [dbo].[mj_kmtz_t2] ADD CONSTRAINT [PK_mj_kmtz_t2] PRIMARY KEY CLUSTERED ([itemid])
WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON)  
ON [PRIMARY]
GO

