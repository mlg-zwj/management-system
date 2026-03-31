<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="订单号" prop="orderNo">
        <el-input
          v-model="queryParams.orderNo"
          placeholder="请输入订单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable style="width: 200px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待确认" :value="0" />
          <el-option label="已确认" :value="1" />
          <el-option label="部分入库" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['purchase:order:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['purchase:order:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['purchase:order:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="orderList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="订单号" align="center" prop="orderNo" width="160" />
      <el-table-column label="供应商" align="center" prop="partnerName" :show-overflow-tooltip="true" />
      <el-table-column label="联系人" align="center" prop="contactPerson" width="100" />
      <el-table-column label="联系电话" align="center" prop="contactPhone" width="120" />
      <el-table-column label="订单金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="下单日期" align="center" prop="orderDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.orderDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="到货日期" align="center" prop="expectedDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待确认</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">已确认</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="info">部分入库</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="采购员" align="center" prop="buyerName" width="100" />
      <el-table-column label="联系方式" align="center" prop="buyerPhone" width="140" />
      <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['purchase:order:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['purchase:order:remove']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="700px" append-to-body>
      <el-form ref="orderRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="订单号" prop="orderNo">
              <el-input v-model="form.orderNo" placeholder="请输入订单号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="partnerId">
              <el-select v-model="form.partnerId" placeholder="请选择供应商" style="width: 100%" @change="handlePartnerChange">
                <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="联系人" prop="contactPerson">
              <el-input v-model="form.contactPerson" placeholder="请输入联系人" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话" prop="contactPhone">
              <el-input v-model="form.contactPhone" placeholder="请输入联系电话" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="订单金额" prop="totalAmount">
              <el-input-number v-model="form.totalAmount" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="采购员" prop="buyerName">
              <el-input v-model="form.buyerName" placeholder="采购员" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系方式" prop="buyerPhone">
              <el-input v-model="form.buyerPhone" placeholder="联系方式" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="下单日期" prop="orderDate">
              <el-date-picker
                clearable
                v-model="form.orderDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择"
                style="width: 100%"
                :disabled-date="disabledOrderDate"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货日期" prop="expectedDate">
              <el-date-picker
                clearable
                v-model="form.expectedDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择"
                style="width: 100%"
                :disabled-date="disabledExpectedDate"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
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

<script setup name="PurchaseOrder">
import { listPurchaseOrder, getPurchaseOrder, delPurchaseOrder, addPurchaseOrder, updatePurchaseOrder } from "@/api/purchase/order";
import { getInfo } from "@/api/login";
import { listPartner } from "@/api/system/partner";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();

const orderList = ref([]);
const partnerOptions = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const currentBuyer = ref({});

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    orderNo: undefined,
    partnerId: undefined,
    status: undefined
  },
  rules: {
    orderNo: [{ required: true, message: "订单号不能为空", trigger: "blur" }],
    partnerId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
    expectedDate: [{
      validator: (_rule, value, callback) => {
        const orderDate = parseDateValue(form.value.orderDate);
        const expectedDate = parseDateValue(value);
        if (orderDate && expectedDate && expectedDate.getTime() < orderDate.getTime()) {
          callback(new Error('预计到货日期不能早于下单日期'));
          return;
        }
        callback();
      },
      trigger: "change"
    }]
  }
});

const { queryParams, form, rules } = toRefs(data);

function parseDateValue(value) {
  if (!value) {
    return null;
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return null;
  }
  date.setHours(0, 0, 0, 0);
  return date;
}

function disabledOrderDate(date) {
  const expectedDate = parseDateValue(form.value.expectedDate);
  if (!expectedDate) {
    return false;
  }
  const current = new Date(date);
  current.setHours(0, 0, 0, 0);
  return current.getTime() > expectedDate.getTime();
}

function disabledExpectedDate(date) {
  const orderDate = parseDateValue(form.value.orderDate);
  if (!orderDate) {
    return false;
  }
  const current = new Date(date);
  current.setHours(0, 0, 0, 0);
  return current.getTime() < orderDate.getTime();
}

function normalizeOrderForm(source = {}) {
  return {
    id: source.id,
    orderNo: source.orderNo ?? source.order_no,
    requestId: source.requestId ?? source.request_id,
    requestNo: source.requestNo ?? source.request_no,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    contactPerson: source.contactPerson ?? source.contact_person,
    contactPhone: source.contactPhone ?? source.contact_phone,
    totalAmount: source.totalAmount ?? source.total_amount ?? 0,
    status: source.status,
    orderDate: source.orderDate ?? source.order_date,
    expectedDate: source.expectedDate ?? source.expected_date,
    paymentStatus: source.paymentStatus ?? source.payment_status,
    paymentAmount: source.paymentAmount ?? source.payment_amount,
    buyerId: source.buyerId ?? source.buyer_id,
    buyerName: source.buyerName ?? source.buyer_name,
    buyerPhone: source.buyerPhone ?? source.buyer_phone,
    remark: source.remark
  };
}

function fillCurrentBuyerFields() {
  form.value.buyerId = currentBuyer.value.userId;
  form.value.buyerName = currentBuyer.value.nickName;
  form.value.buyerPhone = currentBuyer.value.phonenumber;
}

function handlePartnerChange(partnerId) {
  const partner = partnerOptions.value.find(item => item.id === partnerId);
  if (!partner) {
    return;
  }
  form.value.partnerName = partner.partnerName;
  if (!form.value.contactPerson) {
    form.value.contactPerson = partner.contactName;
  }
  if (!form.value.contactPhone) {
    form.value.contactPhone = partner.contactPhone;
  }
}

function getList() {
  loading.value = true;
  listPurchaseOrder(queryParams.value).then(response => {
    orderList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function getPartnerOptions() {
  listPartner({ pageSize: 1000 }).then(response => {
    partnerOptions.value = response.rows;
  });
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function handleAdd() {
  reset();
  form.value.orderNo = generateOrderNo();
  fillCurrentBuyerFields();
  open.value = true;
  title.value = "添加采购订单";
}

function handleUpdate(row) {
  reset();
  const orderId = row.id || ids.value;
  getPurchaseOrder(orderId).then(response => {
    form.value = normalizeOrderForm(response.data || response);
    open.value = true;
    title.value = "修改采购订单";
  });
}

function generateOrderNo() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  const hours = String(now.getHours()).padStart(2, '0');
  const minutes = String(now.getMinutes()).padStart(2, '0');
  const seconds = String(now.getSeconds()).padStart(2, '0');
  return `PO${year}${month}${day}${hours}${minutes}${seconds}`;
}

function submitForm() {
  proxy.$refs["orderRef"].validate(valid => {
    if (valid) {
      handlePartnerChange(form.value.partnerId);
      if (form.value.id != undefined) {
        updatePurchaseOrder(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addPurchaseOrder(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

function reset() {
  form.value = {
    id: undefined,
    orderNo: undefined,
    partnerName: undefined,
    partnerId: undefined,
    contactPerson: undefined,
    contactPhone: undefined,
    buyerId: undefined,
    buyerName: undefined,
    buyerPhone: undefined,
    totalAmount: 0,
    orderDate: undefined,
    expectedDate: undefined,
    remark: undefined
  };
  proxy.resetForm("orderRef");
}

function getCurrentBuyerInfo() {
  getInfo().then(response => {
    currentBuyer.value = response.user || {};
  }).catch(() => {
    currentBuyer.value = {};
  });
}

function handleDelete(row) {
  const orderIds = row.id || ids.value;
  const orderNos = row?.orderNo || row?.order_no || orderIds;
  ElMessageBox.confirm('是否确认删除采购订单编号为"' + orderNos + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delPurchaseOrder(orderIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function cancel() {
  open.value = false;
  reset();
}

getCurrentBuyerInfo();
getPartnerOptions();
getList();
</script>
