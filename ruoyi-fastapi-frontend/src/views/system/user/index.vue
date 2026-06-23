<template>
  <div class="app-container">
    <el-row :gutter="20">
      <splitpanes
        :horizontal="appStore.device === 'mobile'"
        class="default-theme"
        @resized="handleSidebarResized"
      >
        <!--部门数据-->
        <pane :size="deptPaneSize" min-size="10" max-size="32">
          <el-col>
            <div class="head-container">
              <el-input
                v-model="deptName"
                placeholder="请输入部门名称"
                clearable
                prefix-icon="Search"
                style="margin-bottom: 20px"
              />
            </div>
            <div class="head-container">
              <el-tree
                :data="deptOptions"
                :props="{ label: 'label', children: 'children' }"
                :expand-on-click-node="false"
                :filter-node-method="filterNode"
                ref="deptTreeRef"
                node-key="id"
                highlight-current
                default-expand-all
                @node-click="handleNodeClick"
              />
            </div>
          </el-col>
        </pane>
        <!--用户数据-->
        <pane :size="100 - deptPaneSize">
          <el-col>
            <el-form
              class="user-search-form"
              :model="queryParams"
              ref="queryRef"
              :inline="true"
              v-show="showSearch"
              label-width="64px"
            >
              <el-form-item label="用户名称" prop="userName">
                <el-input
                  v-model="queryParams.userName"
                  placeholder="请输入用户名称"
                  clearable
                  style="width: 180px"
                  @keyup.enter="handleQuery"
                />
              </el-form-item>
              <el-form-item label="手机号码" prop="phonenumber">
                <el-input
                  v-model="queryParams.phonenumber"
                  placeholder="请输入手机号码"
                  clearable
                  style="width: 180px"
                  @keyup.enter="handleQuery"
                />
              </el-form-item>
              <el-form-item label="状态" prop="status">
                <el-select
                  v-model="queryParams.status"
                  placeholder="用户状态"
                  clearable
                  style="width: 180px"
                >
                  <el-option
                    v-for="dict in sys_normal_disable"
                    :key="dict.value"
                    :label="dict.label"
                    :value="dict.value"
                  />
                </el-select>
              </el-form-item>
              <el-form-item label="部门" prop="deptId">
                <el-tree-select
                  v-model="queryParams.deptId"
                  :data="deptOptions"
                  :props="{ value: 'id', label: 'label', children: 'children' }"
                  value-key="id"
                  placeholder="选择部门"
                  clearable
                  check-strictly
                  style="width: 200px"
                  @change="handleQuery"
                />
              </el-form-item>
              <el-form-item label="创建时间" class="create-time-item">
                <el-date-picker
                  v-model="dateRange"
                  value-format="YYYY-MM-DD"
                  type="daterange"
                  range-separator="-"
                  start-placeholder="开始日期"
                  end-placeholder="结束日期"
                  style="width: 240px"
                ></el-date-picker>
              </el-form-item>
              <el-form-item class="search-buttons">
                <el-button type="primary" icon="Search" @click="handleQuery"
                  >搜索</el-button
                >
                <el-button icon="Refresh" @click="resetQuery">重置</el-button>
              </el-form-item>
            </el-form>

            <el-row :gutter="10" class="mb8">
              <el-col :span="1.5">
                <el-button
                  type="primary"
                  plain
                  icon="Plus"
                  @click="handleAdd"
                  v-hasPermi="['system:user:add']"
                  >新增</el-button
                >
              </el-col>
              <el-col :span="1.5">
                <el-button
                  type="success"
                  plain
                  icon="Edit"
                  :disabled="single"
                  @click="handleUpdate"
                  v-hasPermi="['system:user:edit']"
                  >修改</el-button
                >
              </el-col>
              <el-col :span="1.5">
                <el-button
                  type="danger"
                  plain
                  icon="Delete"
                  :disabled="multiple"
                  @click="handleDelete"
                  v-hasPermi="['system:user:remove']"
                  >删除</el-button
                >
              </el-col>
              <el-col :span="1.5">
                <el-button
                  type="info"
                  plain
                  icon="Upload"
                  @click="handleImport"
                  v-hasPermi="['system:user:import']"
                  >导入</el-button
                >
              </el-col>
              <el-col :span="1.5">
                <el-button
                  type="warning"
                  plain
                  icon="Download"
                  @click="handleExport"
                  v-hasPermi="['system:user:export']"
                  >导出</el-button
                >
              </el-col>
              <right-toolbar
                v-model:showSearch="showSearch"
                @queryTable="getList"
                :columns="columns"
              ></right-toolbar>
            </el-row>

            <el-table
              v-loading="loading"
              :data="userList"
              @selection-change="handleSelectionChange"
            >
              <el-table-column type="selection" width="50" align="center" />
              <el-table-column
                label="用户编号"
                align="center"
                key="userId"
                prop="userId"
                v-if="columns.userId.visible"
                width="82"
              />
              <el-table-column
                label="用户名称"
                align="center"
                key="userName"
                prop="userName"
                v-if="columns.userName.visible"
                :show-overflow-tooltip="true"
              />
              <el-table-column
                label="用户昵称"
                align="center"
                key="nickName"
                prop="nickName"
                v-if="columns.nickName.visible"
                :show-overflow-tooltip="true"
              />
              <el-table-column
                label="部门"
                align="center"
                key="deptName"
                prop="dept.deptName"
                v-if="columns.deptName.visible"
                :show-overflow-tooltip="true"
              />
              <el-table-column
                label="角色"
                align="center"
                key="roleGroup"
                v-if="columns.roleGroup.visible"
                :show-overflow-tooltip="true"
              >
                <template #default="scope">
                  <span>{{ scope.row.roleGroup || "-" }}</span>
                </template>
              </el-table-column>
              <el-table-column
                label="岗位"
                align="center"
                key="postGroup"
                v-if="columns.postGroup.visible"
                :show-overflow-tooltip="true"
              >
                <template #default="scope">
                  <span>{{ scope.row.postGroup || "-" }}</span>
                </template>
              </el-table-column>
              <el-table-column
                label="绑定供应商"
                align="center"
                key="partnerName"
                prop="partnerName"
                v-if="columns.partnerName.visible"
                :show-overflow-tooltip="true"
              />
              <el-table-column
                label="手机号码"
                align="center"
                key="phonenumber"
                prop="phonenumber"
                v-if="columns.phonenumber.visible"
                width="120"
              />
              <el-table-column
                label="状态"
                align="center"
                key="status"
                v-if="columns.status.visible"
              >
                <template #default="scope">
                  <el-switch
                    v-model="scope.row.status"
                    active-value="0"
                    inactive-value="1"
                    @change="handleStatusChange(scope.row)"
                  ></el-switch>
                </template>
              </el-table-column>
              <el-table-column
                label="创建时间"
                align="center"
                prop="createTime"
                v-if="columns.createTime.visible"
                width="160"
              >
                <template #default="scope">
                  <span>{{ parseTime(scope.row.createTime) }}</span>
                </template>
              </el-table-column>
              <el-table-column
                label="操作"
                align="center"
                width="180"
                class-name="small-padding fixed-width user-action-column"
              >
                <template #default="scope">
                  <el-tooltip
                    content="工作时间"
                    placement="top"
                  >
                    <el-button
                      link
                      type="primary"
                      icon="Calendar"
                      @click="handleWorkTime(scope.row)"
                      v-hasPermi="['system:user:query']"
                    ></el-button>
                  </el-tooltip>
                  <el-tooltip
                    content="修改"
                    placement="top"
                    v-if="scope.row.userId !== 1"
                  >
                    <el-button
                      link
                      type="primary"
                      icon="Edit"
                      @click="handleUpdate(scope.row)"
                      v-hasPermi="['system:user:edit']"
                    ></el-button>
                  </el-tooltip>
                  <el-tooltip
                    content="删除"
                    placement="top"
                    v-if="scope.row.userId !== 1"
                  >
                    <el-button
                      link
                      type="primary"
                      icon="Delete"
                      @click="handleDelete(scope.row)"
                      v-hasPermi="['system:user:remove']"
                    ></el-button>
                  </el-tooltip>
                  <el-tooltip
                    content="重置密码"
                    placement="top"
                    v-if="scope.row.userId !== 1"
                  >
                    <el-button
                      link
                      type="primary"
                      icon="Key"
                      @click="handleResetPwd(scope.row)"
                      v-hasPermi="['system:user:resetPwd']"
                    ></el-button>
                  </el-tooltip>
                  <el-tooltip
                    content="分配角色"
                    placement="top"
                    v-if="scope.row.userId !== 1"
                  >
                    <el-button
                      link
                      type="primary"
                      icon="CircleCheck"
                      @click="handleAuthRole(scope.row)"
                      v-hasPermi="['system:user:edit']"
                    ></el-button>
                  </el-tooltip>
                </template>
              </el-table-column>
            </el-table>
            <pagination
              v-show="total > 0"
              :total="total"
              v-model:page="queryParams.pageNum"
              v-model:limit="queryParams.pageSize"
              @pagination="getList"
            />
          </el-col>
        </pane>
      </splitpanes>
    </el-row>

    <!-- 添加或修改用户配置对话框 -->
    <el-dialog :title="title" v-model="open" width="760px" append-to-body>
      <el-form :model="form" :rules="rules" ref="userRef" label-width="96px">
        <el-row>
          <el-col :span="12">
            <el-form-item label="用户昵称" prop="nickName">
              <el-input
                v-model="form.nickName"
                placeholder="请输入用户昵称"
                maxlength="30"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="归属部门" prop="deptId">
              <el-tree-select
                v-model="form.deptId"
                :data="enabledDeptOptions"
                :props="{ value: 'id', label: 'label', children: 'children' }"
                value-key="id"
                placeholder="请选择归属部门"
                clearable
                check-strictly
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="手机号码" prop="phonenumber">
              <el-input
                v-model="form.phonenumber"
                placeholder="请输入手机号码"
                maxlength="11"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="邮箱" prop="email">
              <el-input
                v-model="form.email"
                placeholder="请输入邮箱"
                maxlength="50"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item
              label="用户名称"
              prop="userName"
            >
              <el-input
                v-model="form.userName"
                placeholder="请输入用户名称"
                maxlength="30"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              v-if="form.userId == undefined"
              label="用户密码"
              prop="password"
            >
              <el-input
                v-model="form.password"
                placeholder="请输入用户密码"
                type="password"
                maxlength="20"
                show-password
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="用户性别">
              <el-select v-model="form.sex" placeholder="请选择">
                <el-option
                  v-for="dict in sys_user_sex"
                  :key="dict.value"
                  :label="dict.label"
                  :value="dict.value"
                ></el-option>
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态">
              <el-radio-group v-model="form.status">
                <el-radio
                  v-for="dict in sys_normal_disable"
                  :key="dict.value"
                  :value="dict.value"
                  >{{ dict.label }}</el-radio
                >
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="8">
            <el-form-item label="岗位">
              <el-select v-model="form.postIds" multiple placeholder="请选择">
                <el-option
                  v-for="item in postOptions"
                  :key="item.postId"
                  :label="item.postName"
                  :value="item.postId"
                  :disabled="item.status == 1"
                ></el-option>
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="角色">
              <el-select v-model="form.roleIds" multiple placeholder="请选择" @change="handleRoleChange">
                <el-option
                  v-for="item in roleOptions"
                  :key="item.roleId"
                  :label="item.roleName"
                  :value="item.roleId"
                  :disabled="item.status == 1"
                ></el-option>
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item :label="partnerBindLabel" prop="partnerId">
              <el-select
                v-model="form.partnerId"
                :placeholder="partnerBindPlaceholder"
                clearable
                filterable
                style="width: 100%"
                @change="handleSupplierChange"
              >
                <el-option
                  v-for="item in supplierOptions"
                  :key="item.id"
                  :label="item.partnerName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input
                v-model="form.remark"
                type="textarea"
                placeholder="请输入内容"
              ></el-input>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 用户导入对话框 -->
    <el-dialog
      :title="`工作时间维护 - ${currentWorkUser.nickName || currentWorkUser.userName || ''}`"
      v-model="workTimeOpen"
      width="1120px"
      append-to-body
    >
      <el-row :gutter="10" class="mb8">
        <el-col :span="1.5">
          <el-button
            type="primary"
            plain
            icon="Plus"
            @click="handleAddWorkTime"
            v-hasPermi="['system:user:edit']"
          >新增</el-button>
        </el-col>
      </el-row>

      <el-table v-loading="workTimeLoading" :data="userWorkTimeList">
        <el-table-column label="工作日期" align="center" prop="workDate" width="140" />
        <el-table-column label="结束日期" align="center" prop="endDate" width="140">
          <template #default="scope">
            <span>{{ scope.row.endDate || scope.row.workDate }}</span>
          </template>
        </el-table-column>
        <el-table-column label="开始时间" align="center" prop="startTime" width="120" />
        <el-table-column label="结束时间" align="center" prop="endTime" width="120" />
        <el-table-column label="班次类型" align="center" prop="shiftType" width="120" />
        <el-table-column label="状态" align="center" prop="status" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.status === '0'" type="success">正常</el-tag>
            <el-tag v-else type="info">停用</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="备注" align="center" prop="remark" min-width="180" :show-overflow-tooltip="true" />
        <el-table-column label="操作" align="center" width="150" fixed="right" class-name="work-time-action-column">
          <template #default="scope">
            <el-button
              link
              type="primary"
              icon="Edit"
              @click="handleEditWorkTime(scope.row)"
              v-hasPermi="['system:user:edit']"
            >修改</el-button>
            <el-button
              link
              type="primary"
              icon="Delete"
              @click="handleDeleteWorkTime(scope.row)"
              v-hasPermi="['system:user:edit']"
            >删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog :title="workTimeTitle" v-model="workTimeFormOpen" width="520px" append-to-body>
      <el-form :model="workTimeForm" :rules="workTimeRules" ref="workTimeFormRef" label-width="100px">
        <el-form-item label="班次类型" prop="shiftType">
          <el-select v-model="workTimeForm.shiftType" placeholder="请选择班次" style="width: 100%" @change="handleShiftTypeChange">
            <el-option label="白班" value="白班" />
            <el-option label="夜班" value="夜班" />
            <el-option label="加班" value="加班" />
          </el-select>
        </el-form-item>
        <el-form-item label="工作日期" prop="workDate">
          <el-date-picker
            v-model="workTimeForm.workDate"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="请选择工作日期"
            style="width: 100%"
            @change="handleWorkDateChange"
          />
        </el-form-item>
        <el-form-item label="结束日期" prop="endDate">
          <el-date-picker
            v-model="workTimeForm.endDate"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="默认同工作日期，夜班可选次日"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="开始时间" prop="startTime">
          <el-time-picker
            v-model="workTimeForm.startTime"
            value-format="HH:mm:ss"
            format="HH:mm:ss"
            placeholder="请选择开始时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束时间" prop="endTime">
          <el-time-picker
            v-model="workTimeForm.endTime"
            value-format="HH:mm:ss"
            format="HH:mm:ss"
            placeholder="请选择结束时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-radio-group v-model="workTimeForm.status">
            <el-radio value="0">正常</el-radio>
            <el-radio value="1">停用</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="workTimeForm.remark" type="textarea" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitWorkTimeForm">确 定</el-button>
          <el-button @click="workTimeFormOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog
      :title="upload.title"
      v-model="upload.open"
      width="400px"
      append-to-body
    >
      <el-upload
        ref="uploadRef"
        :limit="1"
        accept=".xlsx, .xls"
        :headers="upload.headers"
        :action="upload.url + '?updateSupport=' + upload.updateSupport"
        :disabled="upload.isUploading"
        :on-progress="handleFileUploadProgress"
        :on-success="handleFileSuccess"
        :on-change="handleFileChange"
        :on-remove="handleFileRemove"
        :auto-upload="false"
        drag
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">将文件拖到此处，或<em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip text-center">
            <div class="el-upload__tip">
              <el-checkbox
                v-model="upload.updateSupport"
              />是否更新已经存在的用户数据
            </div>
            <span>仅允许导入xls、xlsx格式文件。</span>
            <el-link
              type="primary"
              :underline="false"
              style="font-size: 12px; vertical-align: baseline"
              @click="importTemplate"
              >下载模板</el-link
            >
          </div>
        </template>
      </el-upload>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitFileForm">确 定</el-button>
          <el-button @click="upload.open = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="User">
import { getToken } from "@/utils/auth";
import useAppStore from "@/store/modules/app";
import {
  changeUserStatus,
  listUser,
  resetUserPwd,
  delUser,
  getUser,
  updateUser,
  addUser,
  deptTreeSelect,
  listUserWorkTimeByUser,
  addUserWorkTime,
  updateUserWorkTime,
  delUserWorkTime,
} from "@/api/system/user";
import { listPartner } from "@/api/system/partner";
import { listSupplier as listEntrustSupplier } from "@/api/entrust/supplier";
import { Splitpanes, Pane } from "splitpanes";
import "splitpanes/dist/splitpanes.css";

const router = useRouter();
const appStore = useAppStore();
const { proxy } = getCurrentInstance();
const { sys_normal_disable, sys_user_sex } = proxy.useDict(
  "sys_normal_disable",
  "sys_user_sex"
);

const userList = ref([]);
const open = ref(false);
const workTimeOpen = ref(false);
const workTimeFormOpen = ref(false);
const loading = ref(true);
const workTimeLoading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const workTimeTitle = ref("");
const dateRange = ref([]);
const deptName = ref("");
const deptOptions = ref(undefined);
const enabledDeptOptions = ref(undefined);
const initPassword = ref(undefined);
const postOptions = ref([]);
const roleOptions = ref([]);
const supplierOptions = ref([]);
const currentWorkUser = ref({});
const userWorkTimeList = ref([]);
const DEPT_PANE_SIZE_STORAGE_KEY = "system-user-dept-pane-size";
const deptPaneSize = ref(getStoredDeptPaneSize());
/*** 用户导入参数 */
const upload = reactive({
  // 是否显示弹出层（用户导入）
  open: false,
  // 弹出层标题（用户导入）
  title: "",
  // 是否禁用上传
  isUploading: false,
  // 是否更新已经存在的用户数据
  updateSupport: 0,
  // 设置上传的请求头部
  headers: { Authorization: "Bearer " + getToken() },
  // 上传的地址
  url: import.meta.env.VITE_APP_BASE_API + "/system/user/importData",
});
// 列显隐信息

const columns = ref({
  userId: { label: "用户编号", visible: true },
  userName: { label: "用户名称", visible: true },
  nickName: { label: "用户昵称", visible: true },
  deptName: { label: "部门", visible: true },
  roleGroup: { label: "角色", visible: true },
  postGroup: { label: "岗位", visible: false },
  partnerName: { label: "绑定供应商", visible: true },
  phonenumber: { label: "手机号码", visible: true },
  status: { label: "状态", visible: true },
  createTime: { label: "创建时间", visible: true },
});

const data = reactive({
  form: {},
  workTimeForm: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    userName: undefined,
    phonenumber: undefined,
    status: undefined,
    deptId: undefined,
  },
  rules: {
    userName: [
      { required: true, message: "用户名称不能为空", trigger: "blur" },
      {
        min: 2,
        max: 20,
        message: "用户名称长度必须介于 2 和 20 之间",
        trigger: "blur",
      },
    ],
    nickName: [
      { required: true, message: "用户昵称不能为空", trigger: "blur" },
    ],
    password: [
      { required: true, message: "用户密码不能为空", trigger: "blur" },
      {
        min: 5,
        max: 20,
        message: "用户密码长度必须介于 5 和 20 之间",
        trigger: "blur",
      },
      {
        pattern: /^[^<>"'|\\]+$/,
        message: "不能包含非法字符：< > \" ' \\\ |",
        trigger: "blur",
      },
    ],
    email: [
      {
        type: "email",
        message: "请输入正确的邮箱地址",
        trigger: ["blur", "change"],
      },
    ],
    phonenumber: [
      {
        pattern: /^1[3|4|5|6|7|8|9][0-9]\d{8}$/,
        message: "请输入正确的手机号码",
        trigger: "blur",
      },
    ],
  },
  workTimeRules: {
    workDate: [{ required: true, message: "工作日期不能为空", trigger: "change" }],
    startTime: [{ required: true, message: "开始时间不能为空", trigger: "change" }],
    endTime: [{ required: true, message: "结束时间不能为空", trigger: "change" }],
  },
});

const { queryParams, form, rules, workTimeForm, workTimeRules } = toRefs(data);

function getStoredDeptPaneSize() {
  const savedSize = Number(localStorage.getItem(DEPT_PANE_SIZE_STORAGE_KEY));
  if (!Number.isFinite(savedSize)) {
    return 16;
  }
  return Math.min(Math.max(savedSize, 10), 32);
}

function handleSidebarResized({ panes } = {}) {
  const nextSize = Number(panes?.[0]?.size);
  if (!Number.isFinite(nextSize)) {
    return;
  }
  const normalizedSize = Math.min(Math.max(nextSize, 10), 32);
  deptPaneSize.value = normalizedSize;
  localStorage.setItem(DEPT_PANE_SIZE_STORAGE_KEY, String(normalizedSize));
}

/** 通过条件过滤节点  */
const filterNode = (value, data) => {
  if (!value) return true;
  return data.label.indexOf(value) !== -1;
};
/** 根据名称筛选部门树 */
watch(deptName, (val) => {
  proxy.$refs["deptTreeRef"].filter(val);
});
/** 查询用户列表 */
function getList() {
  loading.value = true;
  listUser(proxy.addDateRange(queryParams.value, dateRange.value)).then(
    (res) => {
      loading.value = false;
      userList.value = res.rows;
      total.value = res.total;
    }
  ).catch(() => {
    loading.value = false;
  });
}
/** 查询部门下拉树结构 */
function getDeptTree() {
  deptTreeSelect().then((response) => {
    deptOptions.value = response.data;
    enabledDeptOptions.value = filterDisabledDept(
      JSON.parse(JSON.stringify(response.data))
    );
  }).catch(() => {
    deptOptions.value = [];
    enabledDeptOptions.value = [];
  });
}
/** 过滤禁用的部门 */
function filterDisabledDept(deptList) {
  return deptList.filter((dept) => {
    if (dept.disabled) {
      return false;
    }
    if (dept.children && dept.children.length) {
      dept.children = filterDisabledDept(dept.children);
    }
    return true;
  });
}
function normalizePartner(source = {}) {
  return {
    id: source.id,
    partnerName: source.partnerName ?? source.partner_name ?? source.name,
  };
}
function getPartnerRows(response) {
  return response?.rows || response?.data || [];
}
const partnerBindType = computed(() => {
  const roleIds = (form.value.roleIds || []).map((roleId) => Number(roleId));
  const selectedRoles = roleOptions.value.filter((role) => roleIds.includes(Number(role.roleId)));
  if (selectedRoles.some((role) => role.roleKey === "processor" || role.roleName === "加工方")) {
    return "processor";
  }
  if (selectedRoles.some((role) => role.roleKey === "supplier" || role.roleName === "供应商")) {
    return "supplier";
  }
  return "";
});
const partnerBindLabel = computed(() =>
  partnerBindType.value === "processor" ? "绑定加工方" : "绑定供应商"
);
const partnerBindPlaceholder = computed(() => {
  if (partnerBindType.value === "processor") {
    return "加工方账号需要绑定";
  }
  if (partnerBindType.value === "supplier") {
    return "供应商账号需要绑定";
  }
  return "请选择角色后绑定";
});
function getSupplierOptions() {
  const request =
    partnerBindType.value === "processor"
      ? listEntrustSupplier({ page_size: 100, supplier_type: "processor", status: "active" })
      : listPartner({ pageSize: 1000, partnerType: 2 });
  return request.then((response) => {
    supplierOptions.value = getPartnerRows(response).map((item) => normalizePartner(item));
    return supplierOptions.value;
  });
}
function handleSupplierChange(partnerId) {
  const supplier = supplierOptions.value.find((item) => Number(item.id) === Number(partnerId));
  form.value.partnerName = partnerId ? supplier?.partnerName : undefined;
}
function handleRoleChange() {
  form.value.partnerId = undefined;
  form.value.partnerName = undefined;
  getSupplierOptions();
}
/** 节点单击事件 */
function handleNodeClick(data) {
  queryParams.value.deptId = data.id;
  handleQuery();
}
/** 搜索按钮操作 */
function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}
/** 重置按钮操作 */
function resetQuery() {
  dateRange.value = [];
  proxy.resetForm("queryRef");
  queryParams.value.deptId = undefined;
  proxy.$refs.deptTreeRef.setCurrentKey(null);
  handleQuery();
}
/** 删除按钮操作 */
function handleDelete(row) {
  const userIds = row.userId || ids.value;
  proxy.$modal
    .confirm('是否确认删除用户编号为"' + userIds + '"的数据项？')
    .then(function () {
      return delUser(userIds);
    })
    .then(() => {
      getList();
      proxy.$modal.msgSuccess("删除成功");
    })
    .catch(() => {});
}
/** 导出按钮操作 */
function handleExport() {
  proxy.download(
    "system/user/export",
    {
      ...queryParams.value,
    },
    `user_${new Date().getTime()}.xlsx`
  );
}
/** 用户状态修改  */
function handleStatusChange(row) {
  let text = row.status === "0" ? "启用" : "停用";
  proxy.$modal
    .confirm('确认要"' + text + '""' + row.userName + '"用户吗?')
    .then(function () {
      return changeUserStatus(row.userId, row.status);
    })
    .then(() => {
      proxy.$modal.msgSuccess(text + "成功");
    })
    .catch(function () {
      row.status = row.status === "0" ? "1" : "0";
    });
}
/** 更多操作 */
function handleCommand(command, row) {
  switch (command) {
    case "handleResetPwd":
      handleResetPwd(row);
      break;
    case "handleAuthRole":
      handleAuthRole(row);
      break;
    default:
      break;
  }
}
/** 跳转角色分配 */
function handleAuthRole(row) {
  const userId = row.userId;
  router.push("/system/user-auth/role/" + userId);
}
/** 重置密码按钮操作 */
function handleResetPwd(row) {
  proxy
    .$prompt('请输入"' + row.userName + '"的新密码', "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      closeOnClickModal: false,
      inputPattern: /^.{5,20}$/,
      inputErrorMessage: "用户密码长度必须介于 5 和 20 之间",
      inputValidator: (value) => {
        if (/<|>|"|'|\||\\/.test(value)) {
          return "不能包含非法字符：< > \" ' \\\ |";
        }
      },
    })
    .then(({ value }) => {
      resetUserPwd(row.userId, value).then((response) => {
        proxy.$modal.msgSuccess("修改成功，新密码是：" + value);
      });
    })
    .catch(() => {});
}
/** 选择条数  */
function handleSelectionChange(selection) {
  ids.value = selection.map((item) => item.userId);
  single.value = selection.length != 1;
  multiple.value = !selection.length;
}
/** 导入按钮操作 */
function handleImport() {
  upload.title = "用户导入";
  upload.open = true;
  upload.selectedFile = null;
}
/** 下载模板操作 */
function importTemplate() {
  proxy.download(
    "system/user/importTemplate",
    {},
    `user_template_${new Date().getTime()}.xlsx`
  );
}
/**文件上传中处理 */
const handleFileUploadProgress = (event, file, fileList) => {
  upload.isUploading = true;
};
/** 文件选择处理 */
const handleFileChange = (file, fileList) => {
  upload.selectedFile = file;
};
/** 文件删除处理 */
const handleFileRemove = (file, fileList) => {
  upload.selectedFile = null;
};
/** 文件上传成功处理 */
const handleFileSuccess = (response, file, fileList) => {
  upload.open = false;
  upload.isUploading = false;
  proxy.$refs["uploadRef"].handleRemove(file);
  proxy.$alert(
    "<div style='overflow: auto;overflow-x: hidden;max-height: 70vh;padding: 10px 20px 0;'>" +
      response.msg +
      "</div>",
    "导入结果",
    { dangerouslyUseHTMLString: true }
  );
  getList();
};
/** 提交上传文件 */
function submitFileForm() {
  const file = upload.selectedFile;
  if (
    !file ||
    file.length === 0 ||
    (!file.name.toLowerCase().endsWith(".xls") &&
      !file.name.toLowerCase().endsWith(".xlsx"))
  ) {
    proxy.$modal.msgError("请选择后缀为 “xls”或“xlsx”的文件。");
    return;
  }
  proxy.$refs["uploadRef"].submit();
}
/** 重置操作表单 */
function reset() {
  form.value = {
    userId: undefined,
    deptId: undefined,
    userName: undefined,
    nickName: undefined,
    password: undefined,
    phonenumber: undefined,
    email: undefined,
    partnerId: undefined,
    partnerName: undefined,
    sex: undefined,
    status: "0",
    remark: undefined,
    postIds: [],
    roleIds: [],
  };
  proxy.resetForm("userRef");
}
/** 取消按钮 */
function cancel() {
  open.value = false;
  reset();
}
/** 新增按钮操作 */
function handleAdd() {
  reset();
  getUser().then((response) => {
    postOptions.value = response.posts;
    roleOptions.value = response.roles;
    getSupplierOptions();
    open.value = true;
    title.value = "添加用户";
    form.value.password = initPassword.value;
  });
}
/** 修改按钮操作 */
function handleUpdate(row) {
  reset();
  const userId = row.userId || ids.value;
  getUser(userId).then((response) => {
    form.value = response.data;
    postOptions.value = response.posts;
    roleOptions.value = response.roles;
    form.value.postIds = response.postIds;
    form.value.roleIds = response.roleIds;
    getSupplierOptions();
    open.value = true;
    title.value = "修改用户";
    form.value.password = undefined;
  });
}
/** 提交按钮 */
function createWorkTimeForm() {
  return {
    id: undefined,
    userId: undefined,
    workDate: undefined,
    endDate: undefined,
    startTime: "08:00:00",
    endTime: "18:00:00",
    shiftType: "白班",
    status: "0",
    remark: undefined,
  };
}

function resetWorkTimeForm() {
  workTimeForm.value = createWorkTimeForm();
  proxy.resetForm("workTimeFormRef");
}

function loadUserWorkTime(userId) {
  workTimeLoading.value = true;
  listUserWorkTimeByUser(userId)
    .then((response) => {
      userWorkTimeList.value = response.data || [];
    })
    .finally(() => {
      workTimeLoading.value = false;
    });
}

function handleWorkTime(row) {
  currentWorkUser.value = row;
  workTimeOpen.value = true;
  loadUserWorkTime(row.userId);
}

function handleAddWorkTime() {
  resetWorkTimeForm();
  workTimeForm.value.userId = currentWorkUser.value.userId;
  workTimeTitle.value = "新增工作时间";
  workTimeFormOpen.value = true;
}

function handleEditWorkTime(row) {
  resetWorkTimeForm();
  workTimeForm.value = {
    ...createWorkTimeForm(),
    ...row,
  };
  workTimeTitle.value = "修改工作时间";
  workTimeFormOpen.value = true;
}

function getNextDateText(dateText) {
  if (!dateText) {
    return undefined;
  }
  const date = new Date(`${dateText}T00:00:00`);
  date.setDate(date.getDate() + 1);
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function handleShiftTypeChange(shiftType) {
  if (shiftType === "夜班") {
    workTimeForm.value.startTime = "20:00:00";
    workTimeForm.value.endTime = "08:00:00";
    workTimeForm.value.endDate = getNextDateText(workTimeForm.value.workDate);
    return;
  }
  if (shiftType === "白班") {
    workTimeForm.value.startTime = "08:00:00";
    workTimeForm.value.endTime = "18:00:00";
    workTimeForm.value.endDate = workTimeForm.value.workDate;
    return;
  }
  if (shiftType === "加班") {
    workTimeForm.value.startTime = "18:00:00";
    workTimeForm.value.endTime = "21:00:00";
    workTimeForm.value.endDate = workTimeForm.value.workDate;
  }
}

function handleWorkDateChange(workDate) {
  if (workTimeForm.value.shiftType === "夜班") {
    workTimeForm.value.endDate = getNextDateText(workDate);
    return;
  }
  if (!workTimeForm.value.endDate || workTimeForm.value.endDate < workDate) {
    workTimeForm.value.endDate = workDate;
  }
}

function handleDeleteWorkTime(row) {
  proxy.$modal
    .confirm("是否确认删除这条工作时间记录？")
    .then(function () {
      return delUserWorkTime(row.id);
    })
    .then(() => {
      proxy.$modal.msgSuccess("删除成功");
      loadUserWorkTime(currentWorkUser.value.userId);
    })
    .catch(() => {});
}

function submitWorkTimeForm() {
  proxy.$refs["workTimeFormRef"].validate((valid) => {
    if (valid) {
      const request = workTimeForm.value.id
        ? updateUserWorkTime(workTimeForm.value)
        : addUserWorkTime(workTimeForm.value);
      request.then(() => {
        proxy.$modal.msgSuccess(workTimeForm.value.id ? "修改成功" : "新增成功");
        workTimeFormOpen.value = false;
        loadUserWorkTime(currentWorkUser.value.userId);
      });
    }
  });
}

function submitForm() {
  proxy.$refs["userRef"].validate((valid) => {
    if (valid) {
      handleSupplierChange(form.value.partnerId);
      if (form.value.userId != undefined) {
        updateUser(form.value).then((response) => {
          proxy.$modal.msgSuccess("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addUser(form.value).then((response) => {
          proxy.$modal.msgSuccess("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

onMounted(() => {
  getDeptTree();
  getList();
  proxy.getConfigKey("sys.user.initPassword").then((response) => {
    initPassword.value = response.msg;
  });
});
</script>

<style scoped>
:deep(.user-search-form) {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: nowrap;
  overflow-x: auto;
  padding-bottom: 2px;
}

:deep(.user-search-form .el-form-item) {
  margin-right: 0;
  margin-bottom: 10px;
  flex: 0 0 auto;
}

:deep(.user-search-form .el-form-item__label) {
  padding-right: 6px;
}

:deep(.user-search-form .search-buttons .el-form-item__content) {
  gap: 8px;
}

:deep(.user-action-column .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  flex-wrap: nowrap;
  white-space: nowrap;
}

:deep(.user-action-column .el-button) {
  margin-left: 0;
  padding-left: 2px;
  padding-right: 2px;
}

:deep(.work-time-action-column .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex-wrap: nowrap;
  white-space: nowrap;
}

:deep(.work-time-action-column .el-button) {
  margin-left: 0;
}
</style>
