<template>
  <div class="purchase-direct-delivery-page">
    <section class="search-card">
      <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
        <el-form-item label="发货单号" prop="deliveryNo">
          <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="采购单号" prop="purchaseOrderNo">
          <el-input v-model="queryParams.purchaseOrderNo" placeholder="请输入采购单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="模具号" prop="moldNo">
          <el-input v-model="queryParams.moldNo" placeholder="请输入模具号" clearable style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="供应商" prop="materialSupplierId">
          <el-select v-model="queryParams.materialSupplierId" placeholder="请选择供应商" clearable filterable style="width: 220px">
            <el-option v-for="item in supplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="外部收货方" prop="outsourceProcessorId">
          <el-select v-model="queryParams.outsourceProcessorId" placeholder="请选择外部收货方" clearable filterable style="width: 220px">
            <el-option v-for="item in processorOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 180px">
            <el-option label="待发货 / 待外部确认" value="shipping" />
            <el-option label="待本公司确认" value="processor_confirmed" />
            <el-option label="已完成" value="company_confirmed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
          <el-button icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <div class="search-toolbar">
        <div class="search-toolbar__actions">
          <el-button type="primary" @click="openImportDrawer" v-hasPermi="['purchase:directDelivery:add']">EO 兼容导入</el-button>
          <el-button @click="downloadSample">下载示例</el-button>
        </div>
      </div>
    </section>

    <section class="list-card">
      <div class="list-card__header">
        <div>
          <div class="list-card__title">采购外发记录</div>
          <div class="list-card__desc">采购外发由结构化业务请求创建；EO JSON 仅保留为兼容导入。</div>
        </div>
        <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
      </div>

      <el-table v-loading="loading" :data="deliveryList" class="delivery-table">
        <el-table-column label="发货单号" prop="deliveryNo" min-width="170" show-overflow-tooltip />
        <el-table-column label="采购单号" prop="purchaseOrderNo" min-width="170" show-overflow-tooltip />
        <el-table-column label="供应商" prop="materialSupplierName" min-width="160" show-overflow-tooltip />
        <el-table-column label="外部收货方" prop="externalReceiverDisplay" min-width="200" show-overflow-tooltip />
        <el-table-column label="外部地址" prop="externalReceiverAddress" min-width="260" show-overflow-tooltip />
        <el-table-column label="EO 单号" prop="externalOrderNo" min-width="160" show-overflow-tooltip />
        <el-table-column label="模具号" prop="moldNo" min-width="120" show-overflow-tooltip />
        <el-table-column label="物料编码" prop="materialNo" min-width="120" show-overflow-tooltip />
        <el-table-column label="物料名称" prop="materialName" min-width="140" show-overflow-tooltip />
        <el-table-column label="材质" prop="materialMark" min-width="120" show-overflow-tooltip />
        <el-table-column label="规格" prop="specification" min-width="140" show-overflow-tooltip />
        <el-table-column label="发货数量" prop="deliveryQty" width="100" />
        <el-table-column label="外部确认" prop="processorConfirmedQty" width="100" />
        <el-table-column label="公司确认" prop="companyConfirmedQty" width="100" />
        <el-table-column label="虚拟入库" width="100">
          <template #default="{ row }">{{ row.virtualInboundId ? "已生成" : "-" }}</template>
        </el-table-column>
        <el-table-column label="虚拟出库" width="100">
          <template #default="{ row }">{{ row.virtualOutboundId ? "已生成" : "-" }}</template>
        </el-table-column>
        <el-table-column label="发货时间" min-width="160">
          <template #default="{ row }">{{ parseTime(row.supplierDeliveryTime, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
        </el-table-column>
        <el-table-column label="状态" width="130">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ displayStatusLabel(row) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="320">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDetailDialog(row)">查看详情</el-button>
            <el-button
              v-if="row.status === 'shipping' && !row.supplierDeliveryTime"
              link
              type="primary"
              @click="openShipDialog(row)"
              v-hasPermi="['purchase:directDelivery:edit']"
            >
              登记发货
            </el-button>
            <el-button
              v-if="row.status === 'shipping' && row.supplierDeliveryTime"
              link
              type="primary"
              @click="openProcessorConfirm(row)"
              v-hasPermi="['purchase:directDelivery:edit']"
            >
              外部确认
            </el-button>
            <el-button
              v-if="row.status === 'processor_confirmed'"
              link
              type="primary"
              @click="openCompanyConfirm(row)"
              v-hasPermi="['purchase:directDelivery:edit']"
            >
              本公司确认
            </el-button>
            <el-button
              v-if="row.status === 'company_confirmed' && !row.virtualInboundId"
              link
              type="primary"
              @click="handleVirtualInbound(row)"
              v-hasPermi="['purchase:directDelivery:edit']"
            >
              虚拟入库
            </el-button>
            <el-button
              v-if="row.virtualInboundId && !row.virtualOutboundId"
              link
              type="primary"
              @click="openVirtualOutbound(row)"
              v-hasPermi="['purchase:directDelivery:edit']"
            >
              虚拟出库
            </el-button>
            <el-button
              v-if="row.status !== 'company_confirmed' && row.status !== 'cancelled'"
              link
              type="danger"
              @click="handleCancel(row)"
              v-hasPermi="['purchase:directDelivery:edit']"
            >
              取消
            </el-button>
            <el-button
              v-if="row.status !== 'company_confirmed'"
              link
              type="danger"
              @click="handleDelete(row)"
              v-hasPermi="['purchase:directDelivery:remove']"
            >
              删除
            </el-button>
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
    </section>

    <el-drawer v-model="importDrawerOpen" title="EO 兼容导入" size="76%" destroy-on-close>
      <div class="drawer-body">
        <section class="import-panel">
          <div class="import-panel__title">文件上传</div>
          <div class="import-panel__desc">
            已适配 EO 文件格式。`order_no` 仅做 EO 单号展示，不参与采购匹配；系统按 `mold_code + part_no` 匹配采购物料。
          </div>
          <el-upload
            drag
            :auto-upload="false"
            :show-file-list="false"
            accept=".json,application/json"
            :on-change="handleFileChange"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">将 JSON 文件拖到此处，或 <em>点击选择</em></div>
            <template #tip>
              <div class="el-upload__tip">当前示例文件：EO-1779789758-0041_M260099-P6.json</div>
            </template>
          </el-upload>
          <div v-if="importMeta.fileName" class="file-meta">
            <span>文件：{{ importMeta.fileName }}</span>
            <span>大小：{{ formatFileSize(importMeta.fileSize) }}</span>
            <span>解析时间：{{ importMeta.parsedAt || "-" }}</span>
          </div>
        </section>

        <section class="preview-grid">
          <div class="preview-card">
            <div class="preview-card__title">单头预览</div>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="EO 单号">{{ importPreview.header.outsourceOrderNo || "-" }}</el-descriptions-item>
              <el-descriptions-item label="模具号">{{ importPreview.header.moldNo || "-" }}</el-descriptions-item>
              <el-descriptions-item label="供应商地址">{{ importPreview.header.supplierAddress || "-" }}</el-descriptions-item>
              <el-descriptions-item label="导入格式">{{ importPreview.header.formatLabel || "-" }}</el-descriptions-item>
              <el-descriptions-item label="备注" :span="2">{{ importPreview.header.remark || "-" }}</el-descriptions-item>
            </el-descriptions>
          </div>

          <div class="preview-card preview-card--stats">
            <div class="preview-card__title">解析结果</div>
            <div class="stat-list">
              <div class="stat-item">
                <span class="stat-item__label">明细行数</span>
                <span class="stat-item__value">{{ importStats.total }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-item__label">可导入</span>
                <span class="stat-item__value stat-item__value--success">{{ importStats.valid }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-item__label">异常行</span>
                <span class="stat-item__value stat-item__value--danger">{{ importStats.invalid }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-item__label">解析状态</span>
                <el-tag :type="parseStatusTagType">{{ parseStatusLabel }}</el-tag>
              </div>
            </div>
          </div>
        </section>

        <section class="preview-card">
          <div class="preview-card__title">明细预览</div>
          <el-table :data="importPreview.rows" border class="preview-table" max-height="420">
            <el-table-column type="index" label="行号" width="60" align="center" />
            <el-table-column label="模具号" prop="moldNo" min-width="120" show-overflow-tooltip />
            <el-table-column label="物料编码" prop="materialNo" min-width="120" show-overflow-tooltip />
            <el-table-column label="物料名称" prop="materialName" min-width="140" show-overflow-tooltip />
            <el-table-column label="材质" prop="materialMark" min-width="120" show-overflow-tooltip />
            <el-table-column label="规格" prop="specification" min-width="180" show-overflow-tooltip />
            <el-table-column label="发货数量" prop="deliveryQty" width="100" />
            <el-table-column label="匹配采购单" prop="matchedOrderNo" min-width="150" show-overflow-tooltip />
            <el-table-column label="匹配明细" min-width="220">
              <template #default="{ row }">
                {{ matchedDetailText(row) }}
              </template>
            </el-table-column>
            <el-table-column label="匹配状态" width="120">
              <template #default="{ row }">
                <el-tag :type="row.valid ? 'success' : 'danger'">{{ row.valid ? "可导入" : "异常" }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="异常说明" prop="errorMessage" min-width="220" show-overflow-tooltip />
          </el-table>
        </section>

        <section class="preview-card">
          <div class="preview-card__title">原始 JSON</div>
          <pre class="raw-json">{{ importMeta.rawText || "尚未选择文件" }}</pre>
        </section>

        <div class="drawer-footer">
          <el-button @click="resetImportState">清空</el-button>
          <el-button type="primary" :disabled="!currentImportFile" @click="reparseCurrentFile">仅解析</el-button>
          <el-button
            type="success"
            :loading="importing"
            :disabled="importStats.valid === 0 || importStats.invalid > 0"
            @click="submitImport"
            v-hasPermi="['purchase:directDelivery:add']"
          >
            确认导入
          </el-button>
        </div>
      </div>
    </el-drawer>

    <el-dialog v-model="detailOpen" title="采购外发详情" width="860px" append-to-body>
      <el-descriptions v-if="detailRow" :column="2" border>
        <el-descriptions-item label="发货单号">{{ detailRow.deliveryNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="采购单号">{{ detailRow.purchaseOrderNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="外部收货方">{{ detailRow.externalReceiverDisplay || "-" }}</el-descriptions-item>
        <el-descriptions-item label="外部地址">{{ detailRow.externalReceiverAddress || "-" }}</el-descriptions-item>
        <el-descriptions-item label="模具号">{{ detailRow.moldNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="物料编码">{{ detailRow.materialNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="物料名称">{{ detailRow.materialName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="材质">{{ detailRow.materialMark || "-" }}</el-descriptions-item>
        <el-descriptions-item label="规格">{{ detailRow.specification || "-" }}</el-descriptions-item>
        <el-descriptions-item label="发货数量">{{ detailRow.deliveryQty ?? "-" }}</el-descriptions-item>
        <el-descriptions-item label="外部确认">{{ detailRow.processorConfirmedQty ?? "-" }}</el-descriptions-item>
        <el-descriptions-item label="公司确认">{{ detailRow.companyConfirmedQty ?? "-" }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ displayStatusLabel(detailRow) }}</el-descriptions-item>
        <el-descriptions-item label="异常说明" :span="2">{{ detailRow.exceptionRemark || "-" }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detailRow.remark || "-" }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <el-dialog :title="confirmTitle" v-model="confirmOpen" width="520px" append-to-body>
      <el-form ref="confirmRef" :model="confirmForm" :rules="confirmRules" label-width="100px">
        <el-form-item label="确认数量" prop="confirmQty">
          <el-input-number v-model="confirmForm.confirmQty" :precision="3" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="异常说明">
          <el-input v-model="confirmForm.exceptionRemark" type="textarea" :rows="3" placeholder="没有异常可留空" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="confirmForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitConfirm">确定</el-button>
          <el-button @click="confirmOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="登记供应商发货" v-model="shipOpen" width="520px" append-to-body>
      <el-form ref="shipRef" :model="shipForm" :rules="shipRules" label-width="100px">
        <el-form-item label="发货数量" prop="deliveryQty">
          <el-input-number v-model="shipForm.deliveryQty" :precision="3" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="物流单号">
          <el-input v-model="shipForm.logisticsNo" placeholder="可选" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="shipForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitShip">确定</el-button>
          <el-button @click="shipOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="生成虚拟出库" v-model="virtualOutboundOpen" width="520px" append-to-body>
      <el-form ref="virtualOutboundRef" :model="virtualOutboundForm" label-width="110px">
        <el-form-item label="出库单价">
          <el-input-number v-model="virtualOutboundForm.outboundUnitPrice" :precision="4" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="virtualOutboundForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitVirtualOutbound">确定</el-button>
          <el-button @click="virtualOutboundOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseDirectDelivery">
import { computed, getCurrentInstance, onMounted, ref } from "vue";
import { ElLoading, ElMessage, ElMessageBox } from "element-plus";
import { UploadFilled } from "@element-plus/icons-vue";
import { useRoute } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { listProcureSupplier } from "@/api/master/procureSupplier";
import { getPurchaseOrderDetailList, listPurchaseOrder } from "@/api/purchase/order";
import {
  addPurchaseDirectDeliveryBatch,
  cancelPurchaseDirectDelivery,
  companyConfirmPurchaseDirectDelivery,
  createPurchaseDirectDeliveryVirtualInbound,
  createPurchaseDirectDeliveryVirtualOutbound,
  delPurchaseDirectDelivery,
  listPurchaseDirectDelivery,
  processorConfirmPurchaseDirectDelivery,
  supplierShipPurchaseDirectDelivery,
} from "@/api/purchase/directDelivery";

const { proxy } = getCurrentInstance();
const route = useRoute();

const loading = ref(false);
const importing = ref(false);
const showSearch = ref(true);
const total = ref(0);
const deliveryList = ref([]);
const supplierOptions = ref([]);
const processorOptions = ref([]);
const orderOptions = ref([]);
const orderDetailMap = ref(new Map());
const importDrawerOpen = ref(false);
const confirmOpen = ref(false);
const shipOpen = ref(false);
const virtualOutboundOpen = ref(false);
const detailOpen = ref(false);
const currentConfirmType = ref("");
const currentDelivery = ref(null);
const detailRow = ref(null);
const currentImportFile = ref(null);
const confirmTitle = ref("");

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  deliveryNo: undefined,
  purchaseOrderId: undefined,
  purchaseOrderNo: undefined,
  moldNo: undefined,
  materialSupplierId: undefined,
  outsourceProcessorId: undefined,
  status: undefined,
});

const confirmForm = ref({
  confirmQty: 0,
  exceptionRemark: "",
  remark: "",
});

const shipForm = ref({
  deliveryQty: 0,
  logisticsNo: "",
  remark: "",
});

const virtualOutboundForm = ref({
  outboundUnitPrice: 0,
  remark: "",
});

const confirmRules = {
  confirmQty: [{ required: true, message: "请输入确认数量", trigger: "blur" }],
};

const shipRules = {
  deliveryQty: [{ required: true, message: "请输入发货数量", trigger: "blur" }],
};

const importMeta = ref({
  fileName: "",
  fileSize: 0,
  parsedAt: "",
  rawText: "",
});

const importPreview = ref({
  header: {
    outsourceOrderNo: "",
    moldNo: "",
    supplierAddress: "",
    formatLabel: "",
    remark: "",
  },
  rows: [],
});

const importStats = computed(() => {
  const totalCount = importPreview.value.rows.length;
  const validCount = importPreview.value.rows.filter(item => item.valid).length;
  return {
    total: totalCount,
    valid: validCount,
    invalid: Math.max(totalCount - validCount, 0),
  };
});

const parseStatusLabel = computed(() => {
  if (!importPreview.value.rows.length) return "未解析";
  if (importStats.value.invalid === 0) return "解析成功";
  if (importStats.value.valid > 0) return "部分成功";
  return "解析失败";
});

const parseStatusTagType = computed(() => {
  if (!importPreview.value.rows.length) return "info";
  if (importStats.value.invalid === 0) return "success";
  if (importStats.value.valid > 0) return "warning";
  return "danger";
});

function numberValue(value) {
  const numeric = Number(value ?? 0);
  return Number.isFinite(numeric) ? numeric : 0;
}

function formatFileSize(size) {
  const value = numberValue(size);
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / 1024 / 1024).toFixed(2)} MB`;
}

function statusLabel(status) {
  const map = {
    shipping: "待委外确认",
    processor_confirmed: "待本公司确认",
    company_confirmed: "已完成",
    cancelled: "已取消",
  };
  return map[status] || status || "-";
}

function displayStatusLabel(row) {
  if (!row) return "-";
  if (row.status === "shipping") {
    return row.supplierDeliveryTime ? "待外部确认" : "待供应商发货";
  }
  return statusLabel(row.status);
}

function statusTagType(status) {
  const map = {
    shipping: "warning",
    processor_confirmed: "primary",
    company_confirmed: "success",
    cancelled: "info",
  };
  return map[status] || "info";
}

function normalizePartner(source = {}) {
  return {
    id: Number(source.id || 0),
    partnerName: source.partnerName ?? source.partner_name ?? "",
  };
}

function normalizeOrder(source = {}) {
  return {
    id: Number(source.id || 0),
    orderNo: source.orderNo ?? source.order_no ?? "",
    partnerName: source.partnerName ?? source.partner_name ?? "",
    receivePartyId: Number(source.receivePartyId ?? source.receive_party_id ?? 0),
    receivePartyName: source.receivePartyName ?? source.receive_party_name ?? "",
    receiveMode: source.receiveMode ?? source.receive_mode ?? "",
    status: Number(source.status ?? 0),
  };
}

function normalizeOrderDetail(source = {}) {
  return {
    id: Number(source.id || 0),
    materialNo: source.materialNo ?? source.material_no ?? "",
    materialName: source.materialName ?? source.material_name ?? "",
    materialMark: source.materialMark ?? source.material_mark ?? "",
    specification: source.specification ?? "",
    moldNo: source.moldNo ?? source.mold_no ?? "",
    partNo: source.partNo ?? source.part_no ?? "",
    boardPartCode: source.boardPartCode ?? source.board_part_code ?? "",
    partName: source.partName ?? source.part_name ?? "",
    remainingQuantity: numberValue(source.remainingQuantity ?? source.remaining_quantity ?? source.quantity),
  };
}

function normalizeDelivery(source = {}) {
  const externalReceiverName =
    source.externalReceiverName ?? source.external_receiver_name ?? "";
  const externalReceiverAddress =
    source.externalReceiverAddress ?? source.external_receiver_address ?? "";
  const outsourceProcessorName =
    source.outsourceProcessorName ?? source.outsource_processor_name ?? "";
  return {
    id: Number(source.id || 0),
    deliveryNo: source.deliveryNo ?? source.delivery_no ?? "",
    purchaseOrderId: Number(source.purchaseOrderId ?? source.purchase_order_id ?? 0),
    purchaseOrderNo: source.purchaseOrderNo ?? source.purchase_order_no ?? "",
    materialSupplierName: source.materialSupplierName ?? source.material_supplier_name ?? "",
    outsourceProcessorName,
    externalReceiverName,
    externalReceiverDisplay: externalReceiverName || outsourceProcessorName || externalReceiverAddress || "",
    externalOrderNo: source.externalOrderNo ?? source.external_order_no ?? "",
    externalReceiverAddress,
    moldNo: source.moldNo ?? source.mold_no ?? "",
    materialNo: source.materialNo ?? source.material_no ?? "",
    materialName: source.materialName ?? source.material_name ?? "",
    materialMark: source.materialMark ?? source.material_mark ?? "",
    specification: source.specification ?? "",
    deliveryQty: numberValue(source.deliveryQty ?? source.delivery_qty),
    processorConfirmedQty: numberValue(source.processorConfirmedQty ?? source.processor_confirmed_qty),
    companyConfirmedQty: numberValue(source.companyConfirmedQty ?? source.company_confirmed_qty),
    virtualInboundId: Number(source.virtualInboundId ?? source.virtual_inbound_id ?? 0),
    virtualOutboundId: Number(source.virtualOutboundId ?? source.virtual_outbound_id ?? 0),
    inboundUnitPrice: numberValue(source.inboundUnitPrice ?? source.inbound_unit_price),
    outboundUnitPrice: numberValue(source.outboundUnitPrice ?? source.outbound_unit_price),
    supplierDeliveryTime: source.supplierDeliveryTime ?? source.supplier_delivery_time,
    status: source.status ?? "",
    exceptionRemark: source.exceptionRemark ?? source.exception_remark ?? "",
    remark: source.remark ?? "",
  };
}

function getString(source, keys) {
  for (const key of keys) {
    const value = source?.[key];
    if (value !== undefined && value !== null && String(value).trim() !== "") {
      return String(value).trim();
    }
  }
  return "";
}

function matchedDetailText(row) {
  if (!row.matchedDetail) return "-";
  return [row.matchedDetail.moldNo, row.matchedDetail.partNo, row.matchedDetail.materialNo, row.matchedDetail.materialName, row.matchedDetail.specification]
    .filter(Boolean)
    .join(" / ");
}

function sameText(left, right) {
  return String(left ?? "").trim().toUpperCase() === String(right ?? "").trim().toUpperCase();
}

function isImportableOrderStatus(status) {
  return [1, 2, 3].includes(Number(status));
}

function detailPartMatches(detail, partNo) {
  if (!partNo) return true;
  return [detail.partNo, detail.boardPartCode, detail.materialNo].some(candidate => sameText(candidate, partNo));
}

function findDetailMatch(row) {
  const allMatches = [];
  for (const order of orderOptions.value) {
    const details = orderDetailMap.value.get(order.id) || [];
    for (const detail of details) {
      if (numberValue(detail.remainingQuantity) <= 0) continue;
      if (row.moldNo && !sameText(detail.moldNo, row.moldNo)) continue;
      if (!detailPartMatches(detail, row.partNo)) continue;
      allMatches.push({
        orderId: order.id,
        orderNo: order.orderNo,
        orderStatus: order.status,
        orderReceiveMode: order.receiveMode,
        detail,
      });
    }
  }

  if (allMatches.length === 1) return allMatches[0];
  return null;
}

function validatePreviewRow(baseRow) {
  const errors = [];
  if (!baseRow.moldNo) errors.push("缺少模具号");
  if (!baseRow.partNo) errors.push("缺少零件编号");
  if (numberValue(baseRow.deliveryQty) <= 0) errors.push("发货数量必须大于 0");

  const matched = findDetailMatch(baseRow);
  if (!matched) {
    return {
      ...baseRow,
      matchedOrderId: undefined,
      matchedOrderNo: "",
      matchedDetail: null,
      valid: false,
      errorMessage: [...errors, "未匹配到唯一采购明细"].join("；"),
    };
  }

  if (numberValue(baseRow.deliveryQty) > numberValue(matched.detail.remainingQuantity)) {
    errors.push(`发货数量超过可发数量 ${matched.detail.remainingQuantity}`);
  }
  if (!isImportableOrderStatus(matched.orderStatus)) {
    errors.push("采购订单未确认，请先在 /purchase/order 完成确认");
  }

  return {
    ...baseRow,
    matchedOrderId: matched.orderId,
    matchedOrderNo: matched.orderNo,
    matchedDetail: matched.detail,
    valid: errors.length === 0,
    errorMessage: errors.join("；"),
  };
}

function buildRowsFromJson(json) {
  const outsourceOrderNo = getString(json, ["order_no", "outsourceOrderNo"]);
  const moldNo = getString(json, ["mold_code", "moldNo", "mold_no"]);
  const supplierAddress = getString(json, ["supplier_address", "supplierAddress"]);
  const parts = Array.isArray(json?.parts) ? json.parts : [];
  const rows = parts.map(item => {
    const partNo = getString(item, ["part_no", "partNo", "materialNo", "material_no"]);
    return validatePreviewRow({
      outsourceOrderNo,
      moldNo: getString(item, ["mold_code", "moldNo", "mold_no"]) || moldNo,
      partNo,
      materialNo: partNo,
      materialName: getString(item, ["part_name", "partName", "materialName", "material_name"]),
      materialMark: getString(item, ["material", "materialMark", "material_mark"]),
      specification: getString(item, ["spec", "specification"]),
      deliveryQty: numberValue(item?.qty),
      externalReceiverName: getString(json, ["receiver_name", "receiverName"]),
      externalReceiverAddress: supplierAddress,
      remark: supplierAddress,
    });
  });
  return {
    header: {
      outsourceOrderNo,
      moldNo,
      supplierAddress,
      formatLabel: "EO 采购外发清单",
      remark: "",
    },
    rows,
  };
}

async function getList() {
  loading.value = true;
  try {
    const params = {
      ...queryParams.value,
      purchaseOrderNo: undefined,
    };
    const response = await listPurchaseDirectDelivery(params);
    let rows = (response.rows || []).map(item => normalizeDelivery(item));
    if (queryParams.value.purchaseOrderNo) {
      rows = rows.filter(item => item.purchaseOrderNo?.includes(queryParams.value.purchaseOrderNo));
    }
    deliveryList.value = rows;
    total.value = queryParams.value.purchaseOrderNo ? rows.length : response.total || rows.length;
  } finally {
    loading.value = false;
  }
}

async function loadPartnerOptions() {
  const response = await listProcureSupplier({ pageNum: 1, pageSize: 1000 });
  const rows = (response.rows || []).map(item => normalizePartner(item));
  supplierOptions.value = rows;
}

async function loadOrderOptions() {
  const response = await listPurchaseOrder({ pageNum: 1, pageSize: 1000 });
  orderOptions.value = (response.rows || [])
    .map(item => normalizeOrder(item))
    .filter(item => item.status !== 4);
  const processorMap = new Map();
  orderOptions.value.forEach(item => {
    if (item.receivePartyId && item.receivePartyName) {
      processorMap.set(item.receivePartyId, { id: item.receivePartyId, partnerName: item.receivePartyName });
    }
  });
  processorOptions.value = Array.from(processorMap.values());
}

async function loadOrderDetailMap() {
  const map = new Map();
  await Promise.all(
    orderOptions.value.map(async order => {
      const response = await getPurchaseOrderDetailList(order.id);
      map.set(order.id, (response.data || []).map(item => normalizeOrderDetail(item)));
    }),
  );
  orderDetailMap.value = map;
}

function applyOrderFocus() {
  if (route.query.orderId && !queryParams.value.purchaseOrderId) {
    queryParams.value.purchaseOrderId = Number(route.query.orderId);
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  queryParams.value.purchaseOrderId = undefined;
  queryParams.value.purchaseOrderNo = undefined;
  handleQuery();
}

function openImportDrawer() {
  importDrawerOpen.value = true;
}

function openDetailDialog(row) {
  detailRow.value = row;
  detailOpen.value = true;
}

function resetImportState() {
  currentImportFile.value = null;
  importMeta.value = {
    fileName: "",
    fileSize: 0,
    parsedAt: "",
    rawText: "",
  };
  importPreview.value = {
    header: {
      outsourceOrderNo: "",
      moldNo: "",
      supplierAddress: "",
      formatLabel: "",
      remark: "",
    },
    rows: [],
  };
}

function downloadSample() {
  const sample = {
    order_no: "EO-1779789758-0041",
    supplier_address: "山东省青岛市示例地址",
    mold_code: "M260099-P6",
    parts: [
      {
        part_no: "U2-02",
        part_name: "上垫块",
        qty: 2,
        spec: "264.00L*37.00W*38.00T",
        material: "45#",
      },
    ],
  };
  const blob = new Blob([JSON.stringify(sample, null, 2)], { type: "application/json;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "purchase-direct-delivery-sample.json";
  link.click();
  URL.revokeObjectURL(link.href);
}

async function handleFileChange(uploadFile) {
  const file = uploadFile?.raw;
  if (!file) return;
  currentImportFile.value = file;
  await parseImportFile(file);
}

async function reparseCurrentFile() {
  if (!currentImportFile.value) {
    ElMessage.warning("请先选择 JSON 文件");
    return;
  }
  await parseImportFile(currentImportFile.value);
}

async function parseImportFile(file) {
  const text = await file.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch {
    importMeta.value = {
      fileName: file.name,
      fileSize: file.size,
      parsedAt: parseTime(new Date(), "{y}-{m}-{d} {h}:{i}:{s}"),
      rawText: text,
    };
    importPreview.value = {
      header: {
        outsourceOrderNo: "",
        moldNo: "",
        supplierAddress: "",
        formatLabel: "",
        remark: "",
      },
      rows: [
        {
          moldNo: "",
          materialNo: "",
          materialName: "",
          materialMark: "",
          specification: "",
          deliveryQty: 0,
          matchedOrderNo: "",
          matchedDetail: null,
          valid: false,
          errorMessage: "JSON 格式不合法",
        },
      ],
    };
    ElMessage.error("JSON 格式不合法");
    return;
  }

  const preview = buildRowsFromJson(json);
  importMeta.value = {
    fileName: file.name,
    fileSize: file.size,
    parsedAt: parseTime(new Date(), "{y}-{m}-{d} {h}:{i}:{s}"),
    rawText: JSON.stringify(json, null, 2),
  };
  importPreview.value = preview;
  ElMessage.success(`解析完成，可导入 ${preview.rows.filter(item => item.valid).length} 行采购外发`);
}

async function submitImport() {
  const validRows = importPreview.value.rows.filter(item => item.valid && item.matchedDetail);
  if (!validRows.length) {
    ElMessage.warning("没有可导入的明细");
    return;
  }
  if (importStats.value.invalid > 0) {
    ElMessage.warning("存在异常明细，请先修正 JSON");
    return;
  }

  importing.value = true;
  const loadingInstance = ElLoading.service({ text: "正在导入采购外发数据..." });
  try {
    await addPurchaseDirectDeliveryBatch(
      validRows.map(row => ({
        purchaseOrderId: row.matchedOrderId,
        purchaseOrderDetailId: row.matchedDetail.id,
        deliveryQty: row.deliveryQty,
        externalOrderNo: row.outsourceOrderNo,
        externalReceiverName: row.externalReceiverName,
        externalReceiverAddress: importPreview.value.header.supplierAddress,
        importSource: "eo_json",
        sourceType: "purchase_order_detail",
        remark: [row.moldNo, row.materialNo, row.materialName].filter(Boolean).join(" / "),
      })),
    );
    ElMessage.success(`已导入 ${validRows.length} 条采购外发记录`);
    importDrawerOpen.value = false;
    resetImportState();
    await getList();
  } finally {
    importing.value = false;
    loadingInstance.close();
  }
}

function openProcessorConfirm(row) {
  currentDelivery.value = row;
  currentConfirmType.value = "processor";
  confirmTitle.value = "外部收货确认";
  confirmForm.value = {
    confirmQty: numberValue(row.deliveryQty),
    exceptionRemark: "",
    remark: "",
  };
  confirmOpen.value = true;
}

function openShipDialog(row) {
  currentDelivery.value = row;
  shipForm.value = {
    deliveryQty: numberValue(row.deliveryQty),
    logisticsNo: "",
    remark: "",
  };
  shipOpen.value = true;
}

function openCompanyConfirm(row) {
  currentDelivery.value = row;
  currentConfirmType.value = "company";
  confirmTitle.value = "本公司确认到货";
  confirmForm.value = {
    confirmQty: numberValue(row.processorConfirmedQty || row.deliveryQty),
    exceptionRemark: "",
    remark: "",
  };
  confirmOpen.value = true;
}

async function submitConfirm() {
  try {
    await proxy.$refs.confirmRef.validate();
  } catch {
    return;
  }
  if (!currentDelivery.value?.id) return;

  const payload = {
    ...confirmForm.value,
    exceptionFlag: confirmForm.value.exceptionRemark ? 1 : 0,
  };
  if (currentConfirmType.value === "processor") {
    await processorConfirmPurchaseDirectDelivery(currentDelivery.value.id, payload);
    ElMessage.success("外部确认成功");
  } else {
    await companyConfirmPurchaseDirectDelivery(currentDelivery.value.id, payload);
    ElMessage.success("本公司确认成功");
  }
  confirmOpen.value = false;
  await getList();
}

async function submitShip() {
  try {
    await proxy.$refs.shipRef.validate();
  } catch {
    return;
  }
  if (!currentDelivery.value?.id) return;

  await supplierShipPurchaseDirectDelivery(currentDelivery.value.id, {
    deliveryQty: shipForm.value.deliveryQty,
    logisticsNo: shipForm.value.logisticsNo,
    remark: shipForm.value.remark,
  });
  ElMessage.success("供应商发货登记成功");
  shipOpen.value = false;
  await getList();
}

async function handleVirtualInbound(row) {
  await ElMessageBox.confirm(`是否为外发单 "${row.deliveryNo}" 生成虚拟入库？`, "提示", { type: "warning" });
  await createPurchaseDirectDeliveryVirtualInbound(row.id);
  ElMessage.success("虚拟入库生成成功");
  await getList();
}

function openVirtualOutbound(row) {
  currentDelivery.value = row;
  virtualOutboundForm.value = {
    outboundUnitPrice: numberValue(row.outboundUnitPrice || row.inboundUnitPrice),
    remark: "",
  };
  virtualOutboundOpen.value = true;
}

async function submitVirtualOutbound() {
  if (!currentDelivery.value?.id) return;
  await createPurchaseDirectDeliveryVirtualOutbound(currentDelivery.value.id, {
    outboundUnitPrice: virtualOutboundForm.value.outboundUnitPrice,
    remark: virtualOutboundForm.value.remark,
  });
  ElMessage.success("虚拟出库生成成功");
  virtualOutboundOpen.value = false;
  await getList();
}

async function handleCancel(row) {
  await ElMessageBox.confirm(`是否取消直发单 "${row.deliveryNo}"？`, "提示", { type: "warning" });
  await cancelPurchaseDirectDelivery(row.id);
  ElMessage.success("取消成功");
  await getList();
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`是否删除直发单 "${row.deliveryNo}"？`, "提示", { type: "warning" });
  await delPurchaseDirectDelivery(row.id);
  ElMessage.success("删除成功");
  await getList();
}

onMounted(async () => {
  await Promise.all([loadPartnerOptions(), loadOrderOptions()]);
  await loadOrderDetailMap();
  applyOrderFocus();
  await getList();
});
</script>

<style scoped>
.purchase-direct-delivery-page {
  padding: 20px;
  background:
    radial-gradient(circle at top left, rgba(237, 244, 255, 0.9), transparent 32%),
    linear-gradient(180deg, #f4f7fb 0%, #eef3f8 100%);
}

.search-card,
.list-card,
.preview-card,
.import-panel {
  border: 1px solid rgba(209, 219, 231, 0.95);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 16px 40px rgba(15, 23, 42, 0.06);
}

.search-card,
.list-card {
  margin-bottom: 16px;
  padding: 18px 20px;
}

.search-toolbar {
  display: flex;
  justify-content: flex-start;
  margin-top: 4px;
}

.search-toolbar__actions {
  display: flex;
  gap: 12px;
}

.list-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.list-card__title,
.preview-card__title,
.import-panel__title {
  font-size: 18px;
  font-weight: 600;
  color: #0f172a;
}

.list-card__desc,
.import-panel__desc {
  margin-top: 6px;
  color: #64748b;
  line-height: 1.65;
}

.drawer-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding-right: 8px;
}

.preview-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 16px;
}

.preview-card,
.import-panel {
  padding: 18px 20px;
}

.preview-card--stats {
  background: linear-gradient(180deg, #fffdf5 0%, #fff8df 100%);
}

.stat-list {
  display: grid;
  gap: 12px;
  margin-top: 12px;
}

.stat-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.stat-item__label {
  color: #64748b;
}

.stat-item__value {
  font-weight: 700;
  color: #0f172a;
}

.stat-item__value--success {
  color: #15803d;
}

.stat-item__value--danger {
  color: #b91c1c;
}

.file-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-top: 14px;
  color: #475569;
  font-size: 13px;
}

.raw-json {
  margin: 12px 0 0;
  padding: 16px;
  overflow: auto;
  border-radius: 14px;
  background: #0f172a;
  color: #dbeafe;
  font-size: 12px;
  line-height: 1.6;
}

.drawer-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-bottom: 8px;
}

.delivery-table :deep(.el-table__cell),
.preview-table :deep(.el-table__cell) {
  vertical-align: top;
}

@media (max-width: 1200px) {
  .preview-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .purchase-direct-delivery-page {
    padding: 12px;
  }

  .list-card__header {
    flex-direction: column;
  }

  .search-toolbar__actions {
    flex-wrap: wrap;
  }
}
</style>
