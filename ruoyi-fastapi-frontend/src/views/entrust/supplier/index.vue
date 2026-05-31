<template>
   <div class="app-container">
      <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch" label-width="68px">
         <el-form-item label="名称" prop="name">
            <el-input v-model="queryParams.name" placeholder="请输入名称" clearable style="width: 200px" @keyup.enter="handleQuery" />
         </el-form-item>
         <el-form-item label="分类" prop="category">
            <el-input v-model="queryParams.category" placeholder="输入分类搜索" clearable style="width: 160px" @keyup.enter="handleQuery" />
         </el-form-item>
         <el-form-item label="状态" prop="status">
            <el-select v-model="queryParams.status" placeholder="状态" clearable style="width: 100px">
               <el-option label="启用" value="active" />
               <el-option label="停用" value="disabled" />
            </el-select>
         </el-form-item>
         <el-form-item>
            <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
            <el-button icon="Refresh" @click="resetQuery">重置</el-button>
         </el-form-item>
      </el-form>

      <el-row :gutter="10" class="mb8">
         <el-col :span="1.5">
            <el-button type="primary" plain icon="Plus" @click="handleAdd">新增</el-button>
         </el-col>
         <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
      </el-row>

      <el-table v-loading="loading" :data="supplierList" class="supplier-table">
         <el-table-column label="名称" prop="name" min-width="200" show-overflow-tooltip />
         <el-table-column label="分类" align="center" prop="category" min-width="140" show-overflow-tooltip />
         <el-table-column label="法定代表人" align="center" prop="legal_rep" width="90" />
         <el-table-column label="联系人" align="center" prop="contact_name" width="80" />
         <el-table-column label="电话" align="center" prop="contact_phone" width="120" />
         <el-table-column label="邮箱" prop="contact_email" min-width="160" show-overflow-tooltip />
         <el-table-column label="信用代码" prop="credit_code" min-width="160" show-overflow-tooltip />
         <el-table-column label="状态" align="center" prop="status" width="70">
            <template #default="scope">
               <el-tag v-if="scope.row.status === 'active'" type="success">启用</el-tag>
               <el-tag v-else type="info">停用</el-tag>
            </template>
         </el-table-column>
         <el-table-column v-if="isAdmin" label="关联账号" align="center" width="120">
            <template #default="scope">
               <el-tag v-if="scope.row.link_username" type="success" size="small">{{ scope.row.link_username }}</el-tag>
               <span v-else style="color:#999">未关联</span>
            </template>
         </el-table-column>
         <el-table-column label="操作" align="center" min-width="200" fixed="right" class-name="small-padding fixed-width col-actions">
            <template #default="scope">
               <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)">修改</el-button>
               <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)">删除</el-button>
               <el-button v-if="!isProcessor" link type="success" icon="ChatDotRound" @click="handleChat(scope.row)">对话</el-button>
            </template>
         </el-table-column>
      </el-table>

      <pagination v-show="total > 0" :total="total" v-model:page="queryParams.page_num" v-model:limit="queryParams.page_size" @pagination="getList" />

      <!-- 添加或修改对话框 -->
      <el-dialog :title="title" v-model="open" width="700px" append-to-body>
         <el-form ref="supplierRef" :model="form" :rules="rules" label-width="110px">
            <el-divider content-position="left">基本信息</el-divider>
            <el-row :gutter="20">
               <el-col :span="12">
                  <el-form-item label="名称" prop="name">
                     <el-input v-model="form.name" placeholder="请输入名称" />
                  </el-form-item>
               </el-col>
               <el-col :span="24">
                  <el-form-item label="分类" prop="category">
                     <el-input
                        v-model="form.category"
                        placeholder="多个分类用 / 分隔，如 快丝/中丝/慢丝"
                        clearable
                        style="width:100%"
                     />
                  </el-form-item>
               </el-col>
            </el-row>
            <el-row :gutter="20">
               <el-col :span="12">
                  <el-form-item label="状态" prop="status">
                     <el-select v-model="form.status" placeholder="请选择状态" style="width:100%">
                        <el-option label="启用" value="active" />
                        <el-option label="停用" value="disabled" />
                     </el-select>
                  </el-form-item>
               </el-col>
            </el-row>

            <el-divider content-position="left">联系信息（合同自动填充）</el-divider>
            <el-row :gutter="20">
               <el-col :span="12">
                  <el-form-item label="法定代表人" prop="legal_rep">
                     <el-input v-model="form.legal_rep" placeholder="合同乙方法定代表人" />
                  </el-form-item>
               </el-col>
               <el-col :span="12">
                  <el-form-item label="联系人" prop="contact_name">
                     <el-input v-model="form.contact_name" placeholder="日常联系人" />
                  </el-form-item>
               </el-col>
            </el-row>
            <el-row :gutter="20">
               <el-col :span="12">
                  <el-form-item label="联系电话" prop="contact_phone">
                     <el-input v-model="form.contact_phone" placeholder="联系电话" />
                  </el-form-item>
               </el-col>
               <el-col :span="12">
                  <el-form-item label="联系邮箱" prop="contact_email">
                     <el-input v-model="form.contact_email" placeholder="合同发送收件邮箱" />
                  </el-form-item>
               </el-col>
            </el-row>
            <el-row :gutter="20">
               <el-col :span="24">
                  <el-form-item label="统一社会信用代码" prop="credit_code">
                     <el-input v-model="form.credit_code" placeholder="18位统一社会信用代码" maxlength="18" show-word-limit />
                  </el-form-item>
               </el-col>
            </el-row>

            <el-divider content-position="left">地址信息</el-divider>
            <el-form-item label="省市区" prop="regionPath">
               <el-cascader
                  v-model="regionPath"
                  :options="regionOptions"
                  :props="regionCascaderProps"
                  filterable
                  clearable
                  placeholder="请选择省 / 市 / 区"
                  style="width: 100%"
                  @change="onRegionChange"
               />
            </el-form-item>
            <el-form-item label="详细地址" prop="address">
               <el-input v-model="form.address" placeholder="街道、门牌号等详细地址" />
            </el-form-item>

            <el-divider content-position="left">合同信息</el-divider>
            <el-row :gutter="20">
               <el-col :span="12">
                  <el-form-item label="框架合同额度" prop="contract_amount">
                     <el-input-number v-model="form.contract_amount" :min="0" :precision="2" placeholder="元" style="width:100%" />
                  </el-form-item>
               </el-col>
               <el-col :span="12">
                  <el-form-item label="参考单价" prop="base_price">
                     <el-input-number v-model="form.base_price" :min="0" :precision="2" placeholder="元" style="width:100%" />
                  </el-form-item>
               </el-col>
            </el-row>
            <el-row :gutter="20">
               <el-col :span="12">
                  <el-form-item label="合同起始日期" prop="contract_start">
                     <el-date-picker v-model="form.contract_start" type="date" value-format="YYYY-MM-DD" placeholder="合同起始日期" style="width:100%" />
                  </el-form-item>
               </el-col>
               <el-col :span="12">
                  <el-form-item label="合同终止日期" prop="contract_end">
                     <el-date-picker v-model="form.contract_end" type="date" value-format="YYYY-MM-DD" placeholder="合同终止日期" style="width:100%" />
                  </el-form-item>
               </el-col>
            </el-row>

            <el-form-item v-if="!form.id" label="发送合同">
               <el-checkbox v-model="form.send_contract">
                  保存后立即发送框架合同至联系邮箱
               </el-checkbox>
               <div v-if="form.send_contract" class="form-tip">
                  请确保已填写联系邮箱、分类（钢料/全工序/五金）及合同信息；需配置 SMTP 与合同模板。
               </div>
            </el-form-item>

            <el-divider v-if="isAdmin" content-position="left">登录账号（选填）</el-divider>
            <el-row v-if="isAdmin" :gutter="20">
               <el-col :span="12">
                  <el-form-item label="登录账号" prop="link_username">
                     <el-input v-if="!form.user_id" v-model="form.link_username" placeholder="如：qd_hexing（留空不创建）" />
                     <el-input v-else :model-value="form.link_username" disabled>
                        <template #suffix>
                           <el-tag type="success" size="small">已创建</el-tag>
                        </template>
                     </el-input>
                  </el-form-item>
               </el-col>
               <el-col :span="12">
                  <el-form-item label="登录密码" prop="link_password">
                     <el-input v-if="!form.user_id" v-model="form.link_password" placeholder="默认 admin123" />
                     <el-input v-else model-value="******" disabled />
                  </el-form-item>
               </el-col>
            </el-row>

            <el-form-item label="备注" prop="remark">
               <el-input v-model="form.remark" type="textarea" placeholder="请输入备注" />
            </el-form-item>
         </el-form>
         <template #footer>
            <div class="dialog-footer">
               <el-button type="primary" @click="submitForm">确 定</el-button>
               <el-button @click="cancel">取 消</el-button>
            </div>
         </template>
      </el-dialog>

   </div>
</template>

<script setup name="Supplier">
import { onActivated, onMounted, computed } from 'vue'
import { listSupplier, getSupplier, addSupplier, updateSupplier, delSupplier } from "@/api/entrust/supplier";
import {
   regionOptions,
   regionCascaderProps,
   regionPathFromFields,
   fieldsFromRegionPath,
} from '@/utils/chinaRegion'
import useUserStore from '@/store/modules/user'
import { useRouter } from 'vue-router'
import { ENTRUST_CHAT_PATH } from '@/utils/entrustRoutes'

const router = useRouter();
const { proxy } = getCurrentInstance();
const userStore = useUserStore();
const isAdmin = computed(() => userStore.roles.includes('admin'));
const isProcessor = computed(() => (userStore.roles || []).includes('processor'));

const supplierList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const title = ref("");
const regionPath = ref([]);

const data = reactive({
   form: {},
   queryParams: {
      page_num: 1,
      page_size: 10,
      name: undefined,
      category: undefined,
      status: undefined,
   },
   rules: {
      name: [{ required: true, message: "加工方名称不能为空", trigger: "blur" }],
      contact_email: [{
         validator: (_rule, value, callback) => {
            if (form.value.send_contract && !(value || '').trim()) {
               callback(new Error('发送合同时联系邮箱不能为空'))
            } else {
               callback()
            }
         },
         trigger: ['blur', 'change'],
      }],
   },
});

const { queryParams, form, rules } = toRefs(data);

/** 查询列表 */
function getList() {
   loading.value = true;
   listSupplier(queryParams.value).then(response => {
      supplierList.value = response.rows;
      total.value = response.total;
      loading.value = false;
   }).catch(() => {
      loading.value = false;
   });
}

function cancel() {
   open.value = false;
   reset();
}

function syncRegionPathFromForm() {
   regionPath.value = regionPathFromFields(
      form.value.province,
      form.value.city,
      form.value.district
   );
}

function onRegionChange(path) {
   const fields = fieldsFromRegionPath(path);
   form.value.province = fields.province;
   form.value.city = fields.city;
   form.value.district = fields.district;
}

function reset() {
   regionPath.value = [];
   form.value = {
      name: undefined, supplier_type: 'processor', category: undefined,
      province: undefined, city: undefined, district: undefined, address: undefined,
      legal_rep: undefined, contact_name: undefined, contact_phone: undefined,
      contact_email: undefined, credit_code: undefined,
      rating: undefined, base_price: undefined,
      contract_amount: undefined, contract_start: undefined, contract_end: undefined,
      status: 'active', remark: undefined,
      link_username: undefined, link_password: undefined,
      send_contract: false,
   };
   proxy.resetForm("supplierRef");
}

function handleQuery() {
   queryParams.value.page_num = 1;
   getList();
}

function resetQuery() {
   proxy.resetForm("queryRef");
   handleQuery();
}

function handleAdd() {
   reset();
   open.value = true;
   title.value = "新增加工方";
}

function handleUpdate(row) {
   reset();
   getSupplier(row.id).then(response => {
      form.value = response.data;
      syncRegionPathFromForm();
      open.value = true;
      title.value = "修改加工方";
   });
}

function submitForm() {
   proxy.$refs["supplierRef"].validate(valid => {
      if (valid) {
         onRegionChange(regionPath.value);
         const payload = {
            ...form.value,
            supplier_type: 'processor',
         }
         if (form.value.id != undefined) {
            updateSupplier(form.value.id, payload).then(() => {
               proxy.$modal.msgSuccess("修改成功");
               open.value = false;
               getList();
            });
         } else {
            addSupplier(payload).then((response) => {
               proxy.$modal.msgSuccess(response.msg || "新增成功");
               open.value = false;
               getList();
            });
         }
      }
   });
}

function handleDelete(row) {
   proxy.$modal.confirm('是否确认删除加工方"' + row.name + '"？').then(() => {
      return delSupplier(row.id);
   }).then(() => {
      getList();
      proxy.$modal.msgSuccess("删除成功");
   }).catch(() => {});
}

function handleChat(row) {
   router.push({ path: ENTRUST_CHAT_PATH, query: { supplier_id: row.id } });
}

onMounted(() => getList())
onActivated(() => getList())
</script>

<style scoped>
.supplier-table :deep(.cell) {
   white-space: nowrap;
}
.supplier-table :deep(.col-actions .cell) {
   white-space: nowrap;
}
.form-tip {
   margin-top: 4px;
   font-size: 12px;
   color: #909399;
   line-height: 1.5;
}
</style>
