-- Friendly internal test users for ERP + Agent approval testing.
-- Initial password for all users touched by this script: 123456
-- Scope:
--   1. Rename existing internal pinyin/test accounts to short login names.
--   2. Add more realistic internal users by department, role and post.
--   3. Rename generated supplier-contact accounts such as gys_s02_0101.
--   4. Keep established supplier/processor accounts such as gys_qdhy, boruidi and yuanmao unchanged.

BEGIN;

DO $$
DECLARE
    v_now timestamp := now();
    v_pwd varchar := '$2b$12$sG2oWYXvklqtbMSj2HLPi.tL4JLNdz4EFAIAhZlc53qkjePMAyLmm';
BEGIN
    INSERT INTO public.sys_post(post_id, post_code, post_name, post_sort, status, create_by, create_time, update_by, update_time, remark)
    VALUES
        (101, 'design_engineer', '设计工程师', 101, '0', 'admin', v_now, 'admin', v_now, '设计人员岗位'),
        (102, 'design_supervisor', '设计主管', 102, '0', 'admin', v_now, 'admin', v_now, '设计主管岗位'),
        (103, 'purchase_specialist', '采购专员', 103, '0', 'admin', v_now, 'admin', v_now, '采购人员岗位'),
        (104, 'purchase_supervisor', '采购主管', 104, '0', 'admin', v_now, 'admin', v_now, '采购主管岗位'),
        (105, 'general_manager', '总经理', 105, '0', 'admin', v_now, 'admin', v_now, '总经理岗位'),
        (106, 'planner', '排产员', 106, '0', 'admin', v_now, 'admin', v_now, '排产人员岗位'),
        (107, 'production_supervisor', '生产主管', 107, '0', 'admin', v_now, 'admin', v_now, '生产主管岗位'),
        (108, 'quality_engineer', '品质工程师', 108, '0', 'admin', v_now, 'admin', v_now, '品质人员岗位'),
        (109, 'warehouse_supervisor', '仓储主管', 109, '0', 'admin', v_now, 'admin', v_now, '仓储主管岗位'),
        (110, 'project_manager', '项目经理', 110, '0', 'admin', v_now, 'admin', v_now, '项目人员岗位'),
        (111, 'production_controller', '生管专员', 111, '0', 'admin', v_now, 'admin', v_now, '生管人员岗位'),
        (112, 'outsource_specialist', '委外专员', 112, '0', 'admin', v_now, 'admin', v_now, '委外协调岗位')
    ON CONFLICT (post_id) DO UPDATE
       SET post_code = EXCLUDED.post_code,
           post_name = EXCLUDED.post_name,
           post_sort = EXCLUDED.post_sort,
           status = '0',
           update_by = 'admin',
           update_time = v_now,
           remark = EXCLUDED.remark;

    UPDATE public.sys_dept
       SET leader = CASE dept_id
           WHEN 100 THEN '高峰'
           WHEN 101 THEN '李娜'
           WHEN 102 THEN '罗杰'
           WHEN 105 THEN '秦悦'
           WHEN 112 THEN '孙梅'
           WHEN 113 THEN '吴凯'
           WHEN 114 THEN '周航'
           ELSE leader
       END,
       update_by = 'admin',
       update_time = v_now
     WHERE dept_id IN (100, 101, 102, 105, 112, 113, 114);

    INSERT INTO public.sys_user(
        user_id, dept_id, user_name, nick_name, user_type, email, phonenumber, sex, avatar,
        password, status, del_flag, pwd_update_date, create_by, create_time, update_by, update_time,
        remark, partner_id, partner_name
    )
    VALUES
        (10001, 101, 'zhangsan', '张三', '00', 'zhangsan@qingdao.example', '15810001001', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：张三 / 设计人员，初始密码123456', NULL, NULL),
        (10002, 101, 'lisi', '李四', '00', 'lisi@qingdao.example', '15810001002', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：李四 / 设计主管，初始密码123456', NULL, NULL),
        (10003, 112, 'wangwu', '王五', '00', 'wangwu@qingdao.example', '15810001003', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：王五 / 采购人员，初始密码123456', NULL, NULL),
        (10004, 112, 'zhaoliu', '赵六', '00', 'zhaoliu@qingdao.example', '15810001004', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：赵六 / 采购主管，初始密码123456', NULL, NULL),
        (10005, 100, 'liuqi', '刘七', '00', 'liuqi@qingdao.example', '15810001005', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：刘七 / 总经理，初始密码123456', NULL, NULL),
        (10006, 114, 'zhouhang', '周航', '00', 'zhouhang@qingdao.example', '15810001006', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：周航 / 项目人员，初始密码123456', NULL, NULL),
        (10007, 113, 'sunning', '孙宁', '00', 'sunning@qingdao.example', '15810001007', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：孙宁 / 仓库人员，初始密码123456', NULL, NULL),
        (10008, 105, 'heya', '何雅', '00', 'heya@qingdao.example', '15810001008', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：何雅 / 品质人员，初始密码123456', NULL, NULL),
        (10009, 102, 'linzhi', '林志', '00', 'linzhi@qingdao.example', '15810001009', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：林志 / 排产人员，初始密码123456', NULL, NULL),
        (10010, 102, 'majun', '马军', '00', 'majun@qingdao.example', '15810001010', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：马军 / 排产组长，初始密码123456', NULL, NULL),

        (10101, 101, 'zhangyu', '张宇', '00', 'zhangyu@qingdao.example', '15810001101', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：张宇 / 设计人员，初始密码123456', NULL, NULL),
        (10102, 101, 'lina', '李娜', '00', 'lina@qingdao.example', '15810001102', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：李娜 / 设计主管，初始密码123456', NULL, NULL),
        (10103, 101, 'wanghao', '王浩', '00', 'wanghao@qingdao.example', '15810001103', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：王浩 / 设计主管，初始密码123456', NULL, NULL),
        (10104, 112, 'chenmin', '陈敏', '00', 'chenmin@qingdao.example', '15810001104', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：陈敏 / 采购人员，初始密码123456', NULL, NULL),
        (10105, 112, 'zhaoqiang', '赵强', '00', 'zhaoqiang@qingdao.example', '15810001105', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：赵强 / 采购主管，初始密码123456', NULL, NULL),
        (10106, 112, 'sunmei', '孙梅', '00', 'sunmei@qingdao.example', '15810001106', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：孙梅 / 采购主管，初始密码123456', NULL, NULL),
        (10107, 100, 'gaofeng', '高峰', '00', 'gaofeng@qingdao.example', '15810001107', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：高峰 / 总经理，初始密码123456', NULL, NULL),
        (10108, 100, 'lujing', '陆静', '00', 'lujing@qingdao.example', '15810001108', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：陆静 / 总经理，初始密码123456', NULL, NULL),
        (10109, 102, 'hejun', '何俊', '00', 'hejun@qingdao.example', '15810001109', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：何俊 / 排产人员，初始密码123456', NULL, NULL),
        (10110, 102, 'luojie', '罗杰', '00', 'luojie@qingdao.example', '15810001110', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：罗杰 / 排产组长，初始密码123456', NULL, NULL),
        (10111, 105, 'qinyue', '秦悦', '00', 'qinyue@qingdao.example', '15810001111', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：秦悦 / 品质人员，初始密码123456', NULL, NULL),
        (10112, 113, 'wukai', '吴凯', '00', 'wukai@qingdao.example', '15810001112', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：吴凯 / 仓库人员，初始密码123456', NULL, NULL),

        (10201, 101, 'zhangmin', '张敏', '00', 'zhangmin@qingdao.example', '15810001201', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：张敏 / 设计人员，初始密码123456', NULL, NULL),
        (10202, 101, 'huanglei', '黄磊', '00', 'huanglei@qingdao.example', '15810001202', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：黄磊 / 设计主管，初始密码123456', NULL, NULL),
        (10203, 112, 'liwen', '李文', '00', 'liwen@qingdao.example', '15810001203', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：李文 / 采购人员，初始密码123456', NULL, NULL),
        (10204, 112, 'tangying', '唐颖', '00', 'tangying@qingdao.example', '15810001204', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：唐颖 / 采购主管，初始密码123456', NULL, NULL),
        (10205, 102, 'xuxin', '徐鑫', '00', 'xuxin@qingdao.example', '15810001205', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：徐鑫 / 排产人员，初始密码123456', NULL, NULL),
        (10206, 102, 'chenjie', '陈杰', '00', 'chenjie@qingdao.example', '15810001206', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：陈杰 / 排产组长，初始密码123456', NULL, NULL),
        (10207, 105, 'qianyu', '钱雨', '00', 'qianyu@qingdao.example', '15810001207', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：钱雨 / 品质人员，初始密码123456', NULL, NULL),
        (10208, 113, 'zhoukai', '周凯', '00', 'zhoukai@qingdao.example', '15810001208', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：周凯 / 仓库人员，初始密码123456', NULL, NULL),
        (10209, 114, 'zhenghao', '郑浩', '00', 'zhenghao@qingdao.example', '15810001209', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：郑浩 / 项目人员，初始密码123456', NULL, NULL),
        (10210, 100, 'denglin', '邓琳', '00', 'denglin@qingdao.example', '15810001210', '1', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：邓琳 / 总经理，初始密码123456', NULL, NULL),
        (10211, 102, 'yangfan', '杨帆', '00', 'yangfan@qingdao.example', '15810001211', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：杨帆 / 生管专员，初始密码123456', NULL, NULL),
        (10212, 102, 'shenlei', '沈磊', '00', 'shenlei@qingdao.example', '15810001212', '0', '', v_pwd, '0', '0', v_now, 'admin', v_now, 'admin', v_now, '测试账号：沈磊 / 委外专员，初始密码123456', NULL, NULL)
    ON CONFLICT (user_id) DO UPDATE
       SET dept_id = EXCLUDED.dept_id,
           user_name = EXCLUDED.user_name,
           nick_name = EXCLUDED.nick_name,
           user_type = EXCLUDED.user_type,
           email = EXCLUDED.email,
           phonenumber = EXCLUDED.phonenumber,
           sex = EXCLUDED.sex,
           password = EXCLUDED.password,
           status = '0',
           del_flag = '0',
           pwd_update_date = EXCLUDED.pwd_update_date,
           update_by = 'admin',
           update_time = v_now,
           remark = EXCLUDED.remark,
           partner_id = NULL,
           partner_name = NULL;

    DELETE FROM public.sys_user_role
     WHERE user_id IN (
        10001,10002,10003,10004,10005,10006,10007,10008,10009,10010,
        10101,10102,10103,10104,10105,10106,10107,10108,10109,10110,10111,10112,
        10201,10202,10203,10204,10205,10206,10207,10208,10209,10210,10211,10212
     );

    INSERT INTO public.sys_user_role(user_id, role_id)
    SELECT user_id, role_id
      FROM (
        VALUES
            (10001, 'design_user'), (10002, 'design_manager'), (10003, 'purchase_user'), (10004, 'purchase_manager'),
            (10005, 'general_manager'), (10006, 'project_user'), (10007, 'warehouse_user'), (10008, 'quality_user'),
            (10009, 'production_planner'), (10010, 'production_leader'),
            (10101, 'design_user'), (10102, 'design_manager'), (10103, 'design_manager'), (10104, 'purchase_user'),
            (10105, 'purchase_manager'), (10106, 'purchase_manager'), (10107, 'general_manager'), (10108, 'general_manager'),
            (10109, 'production_planner'), (10110, 'production_leader'), (10111, 'quality_user'), (10112, 'warehouse_user'),
            (10201, 'design_user'), (10202, 'design_manager'), (10203, 'purchase_user'), (10204, 'purchase_manager'),
            (10205, 'production_planner'), (10206, 'production_leader'), (10207, 'quality_user'), (10208, 'warehouse_user'),
            (10209, 'project_user'), (10210, 'general_manager'), (10211, 'production_leader'), (10212, 'production_planner')
      ) AS m(user_id, role_key)
      JOIN public.sys_role r ON r.role_key = m.role_key AND r.del_flag = '0';

    DELETE FROM public.sys_user_post
     WHERE user_id IN (
        10001,10002,10003,10004,10005,10006,10007,10008,10009,10010,
        10101,10102,10103,10104,10105,10106,10107,10108,10109,10110,10111,10112,
        10201,10202,10203,10204,10205,10206,10207,10208,10209,10210,10211,10212
     );

    INSERT INTO public.sys_user_post(user_id, post_id)
    VALUES
        (10001,101),(10002,102),(10003,103),(10004,104),(10005,105),(10006,110),(10007,109),(10008,108),(10009,106),(10010,107),
        (10101,101),(10102,102),(10103,102),(10104,103),(10105,104),(10106,104),(10107,105),(10108,105),(10109,106),(10110,107),(10111,108),(10112,109),
        (10201,101),(10202,102),(10203,103),(10204,104),(10205,106),(10206,107),(10207,108),(10208,109),(10209,110),(10210,105),(10211,111),(10212,112);

    UPDATE public.sys_user AS u
       SET user_name = m.user_name,
           nick_name = m.nick_name,
           email = m.email,
           status = '0',
           del_flag = '0',
           update_by = 'admin',
           update_time = v_now,
           remark = '供应商联系人测试账号，保留原供应商绑定关系'
      FROM (
        VALUES
            (920129, 'gys_hongxing', '青岛宏兴泰', 'hongxing@supplier.example'),
            (920130, 'gys_pengxin', '青岛鹏信', 'pengxin@supplier.example'),
            (920131, 'gys_misimi', '米思米', 'misimi@supplier.example'),
            (920132, 'gys_tenghongda', '青岛腾弘达', 'tenghongda@supplier.example'),
            (920133, 'gys_dengao', '青岛邓澳', 'dengao@supplier.example'),
            (920134, 'gys_keda', '青岛科达', 'keda@supplier.example'),
            (920135, 'gys_nailisen', '江苏耐力森', 'nailisen@supplier.example')
      ) AS m(user_id, user_name, nick_name, email)
     WHERE u.user_id = m.user_id
       AND u.partner_name IS NOT NULL
       AND u.user_name LIKE 'gys\_s%' ESCAPE '\';

    UPDATE public.sys_user AS u
       SET nick_name = m.nick_name,
           update_by = 'admin',
           update_time = v_now
      FROM (
        VALUES
            (10001, '张三'),
            (10002, '李四'),
            (10003, '王五'),
            (10004, '赵六'),
            (10005, '刘七'),
            (10006, '周航'),
            (10007, '孙宁'),
            (10008, '何雅'),
            (10009, '林志'),
            (10010, '马军'),
            (10101, '张宇'),
            (10102, '李娜'),
            (10103, '王浩'),
            (10104, '陈敏'),
            (10105, '赵强'),
            (10106, '孙梅'),
            (10107, '高峰'),
            (10108, '陆静'),
            (10109, '何俊'),
            (10110, '罗杰'),
            (10111, '秦悦'),
            (10112, '吴凯'),
            (10201, '张敏'),
            (10202, '黄磊'),
            (10203, '李文'),
            (10204, '唐颖'),
            (10205, '徐鑫'),
            (10206, '陈杰'),
            (10207, '钱雨'),
            (10208, '周凯'),
            (10209, '郑浩'),
            (10210, '邓琳'),
            (10211, '杨帆'),
            (10212, '沈磊')
      ) AS m(user_id, nick_name)
     WHERE u.user_id = m.user_id
       AND u.partner_name IS NULL;

    PERFORM setval(
        'public.sys_user_user_id_seq',
        GREATEST((SELECT COALESCE(MAX(user_id), 1) FROM public.sys_user), (SELECT last_value FROM public.sys_user_user_id_seq)),
        true
    );

    PERFORM setval(
        'public.sys_post_post_id_seq',
        GREATEST((SELECT COALESCE(MAX(post_id), 1) FROM public.sys_post), (SELECT last_value FROM public.sys_post_post_id_seq)),
        true
    );
END $$;

COMMIT;
