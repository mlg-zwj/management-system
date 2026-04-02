<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" label-width="88px">
      <el-form-item label="整修单号" prop="repairNo">
        <el-input
          v-model="queryParams.repairNo"
          placeholder="请输入整修单号"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="异常环节" prop="abnormalStage">
        <el-select v-model="queryParams.abnormalStage" placeholder="请选择异常环节" clearable style="width: 160px">
          <el-option v-for="item in abnormalStageOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 160px">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="当前节点" prop="currentNode">
        <el-select v-model="queryParams.currentNode" placeholder="请选择当前节点" clearable style="width: 180px">
          <el-option v-for="item in currentNodeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:repair:add']">
          新增
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate()"
          v-hasPermi="['system:repair:edit']"
        >
          修改
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['system:repair:remove']"
        >
          删除
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="repairList" @selection-change="handleSelectionChange" class="no-shadow-table">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="整修单号" prop="repairNo" min-width="180" show-overflow-tooltip />
      <el-table-column label="对象层级" min-width="100">
        <template #default="{ row }">{{ targetLevelLabel(row.targetLevel) }}</template>
      </el-table-column>
      <el-table-column label="项目" prop="projectDisplay" min-width="180" show-overflow-tooltip />
      <el-table-column label="模具" prop="moldDisplay" min-width="160" show-overflow-tooltip />
      <el-table-column label="零件" prop="partDisplay" min-width="160" show-overflow-tooltip />
      <el-table-column label="异常环节" width="120">
        <template #default="{ row }">{{ abnormalStageLabel(row.abnormalStage) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="当前节点" min-width="140">
        <template #default="{ row }">{{ currentNodeLabel(row.currentNode) }}</template>
      </el-table-column>
      <el-table-column label="责任部门" prop="responsibleDeptName" min-width="140" show-overflow-tooltip />
      <el-table-column label="责任人" prop="responsibleUserName" min-width="100" show-overflow-tooltip />
      <el-table-column label="设变影响" width="120">
        <template #default="{ row }">
          <el-tag v-if="Number(row.designChangeImpactFlag || 0) === 1" type="danger">待复核</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="220" class-name="small-padding fixed-width">
        <template #default="{ row }">
          <el-button link type="primary" icon="View" @click="handleDetail(row)">详情</el-button>
          <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['system:repair:edit']">
            修改
          </el-button>
          <el-button link type="danger" icon="Delete" @click="handleDelete(row)" v-hasPermi="['system:repair:remove']">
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

    <el-dialog :title="title" v-model="open" width="920px" append-to-body>
      <el-form ref="repairRef" :model="form" :rules="rules" label-width="110px">
        <el-alert
          title="基础信息仅允许在草稿、待方案提报、验收退回阶段维护，流程状态由整修流转动作控制。"
          type="info"
          :closable="false"
          show-icon
          class="mb12"
        />
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="整修单号">
              <el-input :model-value="form.repairNo || '保存后自动生成'" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="对象层级" prop="targetLevel">
              <el-select v-model="form.targetLevel" style="width: 100%" @change="handleTargetLevelChange">
                <el-option v-for="item in targetLevelOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="项目" prop="projectId">
              <el-select
                v-model="form.projectId"
                filterable
                clearable
                style="width: 100%"
                placeholder="请选择项目"
                @change="handleProjectChange"
              >
                <el-option v-for="item in projectOptions" :key="item.id" :label="projectLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="模具">
              <el-select
                v-model="form.moldId"
                filterable
                clearable
                style="width: 100%"
                placeholder="请选择模具"
                :disabled="Number(form.targetLevel) === 1 || !form.projectId"
                @change="handleMoldChange"
              >
                <el-option v-for="item in moldOptions" :key="item.id" :label="moldLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="零件">
              <el-select
                v-model="form.partId"
                filterable
                clearable
                style="width: 100%"
                placeholder="请选择零件"
                :disabled="Number(form.targetLevel) !== 3 || !form.moldId"
              >
                <el-option v-for="item in partOptions" :key="item.id" :label="partLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="异常环节" prop="abnormalStage">
              <el-select v-model="form.abnormalStage" style="width: 100%" placeholder="请选择异常环节">
                <el-option v-for="item in abnormalStageOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="异常分类">
              <el-input v-model="form.abnormalType" placeholder="请输入异常分类" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="异常描述" prop="abnormalDesc">
          <el-input v-model="form.abnormalDesc" type="textarea" :rows="3" placeholder="请输入异常现象和背景说明" />
        </el-form-item>
        <el-form-item label="异常附件">
          <FileUpload v-model="form.evidenceFiles" :limit="5" :file-type="['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp']" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="优先级">
              <el-select v-model="form.priority" style="width: 100%">
                <el-option v-for="item in priorityOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="整修等级">
              <el-select v-model="form.repairLevel" style="width: 100%">
                <el-option v-for="item in repairLevelOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="计划完成时间">
              <el-date-picker
                v-model="form.planDeadline"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="责任部门" prop="responsibleDeptId">
              <el-tree-select
                v-model="form.responsibleDeptId"
                :data="deptOptions"
                :props="{ value: 'deptId', label: 'deptName', children: 'children' }"
                value-key="deptId"
                check-strictly
                clearable
                filterable
                style="width: 100%"
                @change="handleResponsibleDeptChange"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="责任人">
              <el-select
                v-model="form.responsibleUserId"
                filterable
                clearable
                style="width: 100%"
                placeholder="请选择责任人"
                :disabled="!form.responsibleDeptId"
              >
                <el-option
                  v-for="item in responsibleUserOptions"
                  :key="item.userId"
                  :label="userLabel(item)"
                  :value="item.userId"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="协同部门">
              <el-tree-select
                v-model="form.assistDeptIds"
                :data="deptOptions"
                :props="{ value: 'deptId', label: 'deptName', children: 'children' }"
                value-key="deptId"
                multiple
                show-checkbox
                collapse-tags
                check-strictly
                clearable
                filterable
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">保存</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-drawer v-model="detailOpen" title="整修单流程详情" size="70%">
      <template v-if="detailOrder.id">
        <div class="mb12">
          <el-space wrap>
            <el-tag :type="statusTag(detailOrder.status)">{{ statusLabel(detailOrder.status) }}</el-tag>
            <el-tag v-if="currentNodeLabel(detailOrder.currentNode) !== statusLabel(detailOrder.status) && statusLabel(detailOrder.status) !== '待审批' && statusLabel(detailOrder.status) !== '整改中' && statusLabel(detailOrder.status) !== '待验收'">{{ currentNodeLabel(detailOrder.currentNode) }}</el-tag>
            <el-button v-if="canDo('submit')" type="primary" @click="handleSubmitAction">提交审批</el-button>
            <el-button v-if="canDo('approve')" type="success" @click="handleApproveAction(true)">审批通过</el-button>
            <el-button v-if="canDo('approve')" type="warning" @click="handleApproveAction(false)">审批驳回</el-button>
            <el-button v-if="canDo('submitPlan')" type="primary" @click="handleSubmitPlan">提报方案</el-button>
            <el-button v-if="canDo('planReview')" type="success" @click="handlePlanReviewAction(true)">方案通过</el-button>
            <el-button v-if="canDo('planReview')" type="warning" @click="handlePlanReviewAction(false)">方案退回</el-button>
            <el-button v-if="canDo('progress')" type="primary" @click="handleAddProgress">上报进展</el-button>
            <el-button v-if="canDo('submitAcceptance')" type="primary" @click="handleSubmitAcceptanceAction">提交验收</el-button>
            <el-button v-if="canDo('acceptanceReview')" type="success" @click="handleAcceptanceReviewAction(true)">
              验收通过
            </el-button>
            <el-button v-if="canDo('acceptanceReview')" type="warning" @click="handleAcceptanceReviewAction(false)">
              验收退回
            </el-button>
            <el-button v-if="canDo('complete')" type="success" @click="handleCompleteAction">闭环完成</el-button>
            <el-button v-if="canDo('close')" type="danger" @click="handleCloseAction">关闭整修单</el-button>
          </el-space>
        </div>

        <el-descriptions :column="3" border class="mb12">
          <el-descriptions-item label="整修单号">{{ detailOrder.repairNo || '-' }}</el-descriptions-item>
          <el-descriptions-item label="异常环节">{{ abnormalStageLabel(detailOrder.abnormalStage) }}</el-descriptions-item>
          <el-descriptions-item label="整修等级">{{ repairLevelLabel(detailOrder.repairLevel) }}</el-descriptions-item>
          <el-descriptions-item label="项目">{{ detailOrder.projectDisplay || '-' }}</el-descriptions-item>
          <el-descriptions-item label="模具">{{ detailOrder.moldDisplay || '-' }}</el-descriptions-item>
          <el-descriptions-item label="零件">{{ detailOrder.partDisplay || '-' }}</el-descriptions-item>
          <el-descriptions-item label="责任部门">{{ detailOrder.responsibleDeptName || '-' }}</el-descriptions-item>
          <el-descriptions-item label="责任人">{{ detailOrder.responsibleUserName || '-' }}</el-descriptions-item>
          <el-descriptions-item label="计划完成时间">{{ dateTimeText(detailOrder.planDeadline) }}</el-descriptions-item>
          <el-descriptions-item label="异常描述" :span="3">{{ detailOrder.abnormalDesc || '-' }}</el-descriptions-item>
        </el-descriptions>

        <div class="repair-flow-panel mb12">
          <div class="repair-flow-panel__header">
            <div>
              <div class="repair-flow-panel__title">流程图</div>
              <div class="repair-flow-panel__subtitle">
                当前分支：{{ flowBranchLabel(detailOrder) }} / 当前节点：{{ currentNodeLabel(detailOrder.currentNode) }}
              </div>
            </div>
            <el-tag v-if="Number(detailOrder.status) === 6" type="danger">已关闭</el-tag>
          </div>

          <div class="repair-flow-track">
            <template v-for="(step, index) in buildBusinessFlowSteps(detailOrder, flowDetail)" :key="step.key">
              <div class="repair-flow-step" :class="`is-${step.state}`">
                <div class="repair-flow-step__node">
                  <span v-if="step.state === 'done'">✓</span>
                  <span v-else>{{ index + 1 }}</span>
                </div>
                <div class="repair-flow-step__body">
                  <div class="repair-flow-step__head">
                    <div class="repair-flow-step__name">{{ step.label }}</div>
                    <span
                      v-if="step.eventLabel"
                      class="repair-flow-step__flag"
                      :class="`is-${step.eventType || 'danger'}`"
                    >
                      {{ step.eventLabel }}
                    </span>
                  </div>
                  <div class="repair-flow-step__note">{{ step.eventNote || step.note }}</div>
                </div>
              </div>
              <div
                v-if="index < buildBusinessFlowSteps(detailOrder, flowDetail).length - 1"
                class="repair-flow-step__line"
                :class="{ 'is-active': isBusinessFlowLineActive(index, detailOrder, flowDetail) }"
              />
            </template>
          </div>

        </div>

        <!-- 提交记录表 -->
        <el-table :data="mergedRecords">
          <el-table-column label="类型" width="120">
            <template #default="{ row }">{{ row.typeLabel }}</template>
          </el-table-column>
          <el-table-column label="内容" min-width="220" show-overflow-tooltip>
            <template #default="{ row }">{{ row.content }}</template>
          </el-table-column>
          <el-table-column label="结果" width="100">
            <template #default="{ row }">
              <span v-if="row.result">{{ row.result }}</span>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="提交人" width="100">
            <template #default="{ row }">{{ row.submitter }}</template>
          </el-table-column>
          <el-table-column label="提交时间" min-width="160">
            <template #default="{ row }">{{ dateTimeText(row.time) }}</template>
          </el-table-column>
          <el-table-column label="附件" width="100">
            <template #default="{ row }">
              <el-button v-if="row.attachments && row.attachments.length > 0" type="text" size="small" @click="viewAttachments(row.attachments)">
                查看
              </el-button>
              <span v-else>-</span>
            </template>
          </el-table-column>
        </el-table>
      </template>
    </el-drawer>

    <!-- 提交审批对话框 -->
    <el-dialog
      v-model="submitDialogVisible"
      title="提交审批"
      width="600px"
    >
      <el-form ref="submitFormRef" :model="submitApprovalForm" label-width="100px">
        <el-form-item label="提交说明" required>
          <el-input
            v-model="submitApprovalForm.comment"
            type="textarea"
            :rows="4"
            placeholder="请输入提交说明"
          />
        </el-form-item>
        <el-form-item label="附件上传">
          <FileUpload v-model="submitApprovalForm.attachments" :limit="5" :file-type="['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp']" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="submitDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitRepairApproval">确定</el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 上报进展对话框 -->
    <el-dialog
      v-model="progressDialogVisible"
      title="上报进展"
      width="600px"
    >
      <el-form ref="progressFormRef" :model="progressForm" label-width="100px">
        <el-form-item label="进展描述" required>
          <el-input
            v-model="progressForm.actionDesc"
            type="textarea"
            :rows="4"
            placeholder="请输入本次进展描述"
          />
        </el-form-item>
        <el-form-item label="附件上传">
          <FileUpload v-model="progressForm.attachments" :limit="5" :file-type="['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp']" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="progressDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitProgress">确定</el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 附件列表对话框 -->
    <el-dialog v-model="attachmentListVisible" title="附件列表" width="600px">
      <el-table :data="currentAttachmentList" border>
        <el-table-column label="序号" type="index" width="60" align="center" />
        <el-table-column label="文件名" prop="name" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="180" align="center">
          <template #default="{ row }">
            <el-button v-if="canPreviewAttachment(row)" type="primary" size="small" link @click="previewAttachment(row)">
              预览
            </el-button>
            <el-button type="success" size="small" link @click="downloadAttachment(row)">
              下载
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog v-model="attachmentPreviewVisible" :title="attachmentPreviewTitle" width="80%" append-to-body @closed="resetAttachmentPreview">
      <div v-loading="attachmentPreviewLoading" style="min-height: 240px">
        <template v-if="attachmentPreviewType === 'excel'">
          <el-tabs v-model="attachmentPreviewActiveSheet">
            <el-tab-pane
              v-for="(sheet, sheetName) in attachmentPreviewSheets"
              :key="sheetName"
              :label="`${sheetName} (${sheet.total || 0})`"
              :name="sheetName"
            >
              <el-alert
                v-if="sheet.truncated"
                title="当前仅预览前 200 行数据"
                type="info"
                :closable="false"
                class="mb12"
              />
              <el-table :data="sheet.data || []" border max-height="460">
                <el-table-column
                  v-for="column in sheet.columns || []"
                  :key="column"
                  :prop="column"
                  :label="column"
                  min-width="160"
                  show-overflow-tooltip
                />
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </template>
        <template v-else-if="attachmentPreviewType === 'text'">
          <el-alert
            v-if="attachmentPreviewTruncated"
            title="当前仅预览前 20000 个字符"
            type="info"
            :closable="false"
            class="mb12"
          />
          <el-input v-model="attachmentPreviewText" type="textarea" :rows="22" readonly />
        </template>
        <template v-else-if="attachmentPreviewType === 'image'">
          <div class="repair-attachment-preview-image">
            <img :src="attachmentPreviewUrl" :alt="attachmentPreviewTitle" />
          </div>
        </template>
        <template v-else-if="attachmentPreviewType === 'pdf'">
          <iframe :src="attachmentPreviewUrl" class="repair-attachment-preview-pdf"></iframe>
        </template>
        <template v-else>
          <el-empty description="当前附件类型暂不支持站内预览" />
        </template>
      </div>
    </el-dialog>

    <!-- 通知组件 -->
    <div class="notification-container" v-if="notifications.length > 0">
      <div 
        v-for="notification in notifications" 
        :key="notification.id"
        class="notification-item"
      >
        <div class="notification-header">
          <div class="notification-title">{{ notification.title }}</div>
          <div class="notification-close" @click.stop="removeNotification(notification.id)">
            ×
          </div>
        </div>
        <div class="notification-content" @click="handleNotificationClick(notification)">{{ notification.content }}</div>
        <div class="notification-time">{{ notification.time }}</div>
      </div>
    </div>
  </div>
</template>

<script setup name="Repair">
import { getCurrentInstance, onMounted, ref, watch, computed } from "vue";
import { useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import FileUpload from "@/components/FileUpload";
import {
  addRepair,
  addRepairProgress,
  approveRepair,
  closeRepair,
  completeRepair,
  delRepair,
  getRepair,
  getRepairFlow,
  listRepair,
  previewRepairAttachment,
  reviewRepairAcceptance,
  reviewRepairPlan,
  submitRepair,
  submitRepairAcceptance,
  submitRepairPlan,
  updateRepair,
} from "@/api/system/repair";
import { listProject } from "@/api/system/project";
import { listMold } from "@/api/system/mold";
import { listPart } from "@/api/system/part";
import { listDept } from "@/api/system/dept";
import { listUser } from "@/api/system/user";
import { parseTime } from "@/utils/ruoyi";
import useUserStore from "@/store/modules/user";

const targetLevelOptions = [
  { label: "项目级", value: 1 },
  { label: "模具级", value: 2 },
  { label: "零件级", value: 3 },
];

const abnormalStageOptions = [
  { label: "设计异常", value: 1 },
  { label: "采购异常", value: 2 },
  { label: "加工异常", value: 3 },
  { label: "装配异常", value: 4 },
  { label: "试模异常", value: 5 },
  { label: "工艺改善", value: 6 },
];

const priorityOptions = [
  { label: "高", value: 1 },
  { label: "中", value: 2 },
  { label: "低", value: 3 },
];

const repairLevelOptions = [
  { label: "简单", value: 1 },
  { label: "复杂", value: 2 },
];

const statusOptions = [
  { label: "草稿", value: 1 },
  { label: "待审批", value: 2 },
  { label: "整改中", value: 3 },
  { label: "待验收", value: 4 },
  { label: "已完成", value: 5 },
  { label: "已关闭", value: 6 },
];

const currentNodeOptions = [
  { label: "草稿", value: "draft" },
  { label: "审批", value: "approve" },
  { label: "方案提报", value: "plan_submit" },
  { label: "方案评审", value: "plan_review" },
  { label: "设计整改", value: "process_design" },
  { label: "采购整改", value: "process_purchase" },
  { label: "加工整改-简单", value: "process_machining_simple" },
  { label: "加工整改-复杂", value: "process_machining_complex" },
  { label: "装配整改", value: "process_assembly" },
  { label: "试模整改", value: "process_trial" },
  { label: "工艺改善整改", value: "process_process_improvement" },
  { label: "验收", value: "acceptance" },
  { label: "闭环确认", value: "schedule_confirm" },
  { label: "归档", value: "archive" },
  { label: "关闭", value: "closed" },
];

const queryRef = ref();
const repairRef = ref();
const submitFormRef = ref();
const loading = ref(false);
const showSearch = ref(true);
const single = ref(true);
const multiple = ref(true);
const ids = ref([]);
const total = ref(0);
const repairList = ref([]);
const open = ref(false);
const detailOpen = ref(false);
const submitDialogVisible = ref(false);
const title = ref("");
const activeTab = ref("plan");
const projectOptions = ref([]);
const moldOptions = ref([]);
const partOptions = ref([]);
const deptOptions = ref([]);
const responsibleUserOptions = ref([]);
const detailOrder = ref({});
const flowDetail = ref(newFlowDetail());
const submitApprovalForm = ref({
  comment: '',
  attachments: []
});
const progressDialogVisible = ref(false);
const progressFormRef = ref();
const progressForm = ref({
  actionDesc: '',
  attachments: []
});
const attachmentListVisible = ref(false);
const currentAttachmentList = ref([]);
const attachmentPreviewVisible = ref(false);
const attachmentPreviewLoading = ref(false);
const attachmentPreviewTitle = ref("附件预览");
const attachmentPreviewType = ref("");
const attachmentPreviewSheets = ref({});
const attachmentPreviewText = ref("");
const attachmentPreviewUrl = ref("");
const attachmentPreviewTruncated = ref(false);
const attachmentPreviewActiveSheet = ref("");
const currentAttachmentPreviewSheet = computed(
  () => attachmentPreviewSheets.value?.[attachmentPreviewActiveSheet.value] || { columns: [], data: [], total: 0, truncated: false }
);

// 获取用户信息
const userStore = useUserStore();

// 通知相关
const notifications = ref([]);
let notificationId = 0;

function parseAttachmentList(value) {
  if (!value) {
    return [];
  }
  const items = Array.isArray(value) ? value : String(value).split(",");
  return items
    .map((item) => {
      if (!item) {
        return null;
      }
      if (typeof item === "object") {
        const url = item.url || item.fileUrl || item.file_url || "";
        const name = item.name || item.fileName || item.file_name || extractFileName(url);
        return url || name ? { name: name || extractFileName(url), url } : null;
      }
      const url = String(item).trim();
      return url ? { name: extractFileName(url), url } : null;
    })
    .filter(Boolean);
}

function extractFileName(value) {
  if (!value) {
    return "";
  }
  const normalized = String(value).split("?")[0].replace(/\\/g, "/");
  return decodeURIComponent(normalized.substring(normalized.lastIndexOf("/") + 1));
}

function buildAttachmentFromName(name, candidates = []) {
  const trimmedName = String(name || "").trim();
  if (!trimmedName) {
    return null;
  }
  const matched = candidates.find((item) => extractFileName(item?.url) === trimmedName);
  return matched || null;
}

function resolveAttachmentUrl(url) {
  if (!url) {
    return "";
  }
  if (/^https?:\/\//i.test(url)) {
    return url;
  }
  const baseUrl = import.meta.env.VITE_APP_BASE_API || "";
  if (!baseUrl) {
    return url;
  }
  return url.startsWith("/") ? `${baseUrl}${url}` : `${baseUrl}/${url}`;
}

function openAttachment(attachment) {
  const targetUrl = resolveAttachmentUrl(attachment?.url);
  if (!targetUrl) {
    return false;
  }
  const link = document.createElement("a");
  link.href = targetUrl;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  return true;
}

function getAttachmentExtension(attachment) {
  const fileName = extractFileName(attachment?.name || attachment?.url || "");
  const dotIndex = fileName.lastIndexOf(".");
  return dotIndex >= 0 ? fileName.substring(dotIndex + 1).toLowerCase() : "";
}

function canPreviewAttachment(attachment) {
  return ["xls", "xlsx", "csv", "txt", "log", "pdf", "png", "jpg", "jpeg", "gif", "bmp", "webp", "svg"].includes(getAttachmentExtension(attachment));
}

function isImageAttachment(attachment) {
  return ["png", "jpg", "jpeg", "gif", "bmp", "webp", "svg"].includes(getAttachmentExtension(attachment));
}

function isPdfAttachment(attachment) {
  return getAttachmentExtension(attachment) === "pdf";
}

function resetAttachmentPreview() {
  attachmentPreviewType.value = "";
  attachmentPreviewTitle.value = "附件预览";
  attachmentPreviewSheets.value = {};
  attachmentPreviewText.value = "";
  attachmentPreviewUrl.value = "";
  attachmentPreviewTruncated.value = false;
  attachmentPreviewActiveSheet.value = "";
}

async function openAttachmentPreview(attachment) {
  const resource = attachment?.url;
  if (!resource) {
    ElMessage.warning("暂无可预览附件");
    return false;
  }
  if (isImageAttachment(attachment) || isPdfAttachment(attachment)) {
    resetAttachmentPreview();
    attachmentPreviewTitle.value = attachment?.name || extractFileName(resource) || "文件预览";
    attachmentPreviewType.value = isImageAttachment(attachment) ? "image" : "pdf";
    attachmentPreviewUrl.value = resolveAttachmentUrl(resource);
    attachmentPreviewVisible.value = Boolean(attachmentPreviewUrl.value);
    if (!attachmentPreviewVisible.value) {
      return openAttachment(attachment);
    }
    return true;
  }
  attachmentPreviewLoading.value = true;
  resetAttachmentPreview();
  try {
    const previewResult = dataOf(await previewRepairAttachment(resource));
    if (!previewResult?.type || previewResult.type === "direct") {
      return openAttachment({
        ...attachment,
        url: previewResult?.url || resource,
      });
    }
    attachmentPreviewTitle.value = previewResult.name || extractFileName(resource) || "附件预览";
    attachmentPreviewType.value = previewResult.type;
    if (previewResult.type === "excel") {
      attachmentPreviewSheets.value = previewResult.sheets || {};
      attachmentPreviewActiveSheet.value = Object.keys(attachmentPreviewSheets.value)[0] || "";
    } else if (previewResult.type === "text") {
      attachmentPreviewText.value = previewResult.content || "";
      attachmentPreviewTruncated.value = Boolean(previewResult.truncated);
    }
    attachmentPreviewVisible.value = true;
    return true;
  } catch (error) {
    ElMessage.warning(error?.message || "附件预览失败，已为你切换到直接打开");
    return openAttachment(attachment);
  } finally {
    attachmentPreviewLoading.value = false;
  }
}

function extractAttachmentsFromContent(content = "", attachmentCandidates = []) {
  const attachmentMatch = content.match(/\u9644\u4ef6[:\uff1a]([^\uff0c\u3002]+)/);
  if (!attachmentMatch?.[1]) {
    return {
      content,
      attachments: [],
    };
  }
  const attachments = attachmentMatch[1]
    .split("\u3001")
    .map((name) => name.trim())
    .filter(Boolean)
    .map((name) => buildAttachmentFromName(name, attachmentCandidates))
    .filter(Boolean);
  return {
    content: content.replace(/\uff0c?\u9644\u4ef6[:\uff1a][^\uff0c\u3002]+/g, "").trim(),
    attachments,
  };
}

// 合并记录
function buildMergedRecords() {
  const records = [];
  const processedActions = new Set();
  const repairOrderAttachments = parseAttachmentList(flowDetail.value.repairOrder?.evidenceFiles);

  flowDetail.value.plans.forEach((plan) => {
    records.push({
      typeLabel: "提交方案",
      content: `方案标题：${plan.planTitle || "-"}\n方案内容：${plan.planContent || "-"}`,
      result: planReviewStatusLabel(plan.reviewStatus),
      submitter: plan.submitByName,
      time: plan.createdAt,
      attachments: parseAttachmentList(plan.attachments),
    });
  });

  flowDetail.value.progressList.forEach((progress) => {
    const correspondingAction = flowDetail.value.actions.find((action) => {
      const actionContent = action.actionContent || "";
      const timeDiff = Math.abs(new Date(action.createdAt) - new Date(progress.reportTime));
      return (
        timeDiff < 5000 &&
        action.operatorName === progress.reportUserName &&
        (actionContent.includes(progress.actionDesc) || progress.actionDesc.includes(actionContent))
      );
    });

    if (correspondingAction) {
      processedActions.add(correspondingAction.id);
    }

    records.push({
      typeLabel: "整改进展",
      content: `说明：${progress.actionDesc || "-"}`,
      result: "",
      submitter: progress.reportUserName,
      time: progress.reportTime,
      attachments: parseAttachmentList(progress.attachments),
    });
  });

  flowDetail.value.reviews.forEach((review) => {
    const reviewComment = review.reviewComment || "";
    const correspondingAction = flowDetail.value.actions.find((action) => {
      const actionContent = action.actionContent || "";
      const timeDiff = Math.abs(new Date(action.createdAt) - new Date(review.reviewedAt));
      return (
        timeDiff < 5000 &&
        action.operatorName === review.reviewerName &&
        (actionContent.includes(reviewComment) || reviewComment.includes(actionContent))
      );
    });

    if (correspondingAction) {
      processedActions.add(correspondingAction.id);
    }

    records.push({
      typeLabel: reviewTypeLabel(review.reviewType),
      content: `说明：${reviewComment || "-"}`,
      result: reviewResultLabel(review.reviewResult),
      submitter: review.reviewerName,
      time: review.reviewedAt,
      attachments: [],
    });
  });

  flowDetail.value.acceptances.forEach((acceptance) => {
    const acceptanceComment = acceptance.acceptanceComment || "";
    const correspondingAction = flowDetail.value.actions.find((action) => {
      const actionContent = action.actionContent || "";
      const timeDiff = Math.abs(new Date(action.createdAt) - new Date(acceptance.acceptedAt));
      return (
        timeDiff < 5000 &&
        action.operatorName === acceptance.accepterName &&
        (actionContent.includes(acceptanceComment) || acceptanceComment.includes(actionContent))
      );
    });

    if (correspondingAction) {
      processedActions.add(correspondingAction.id);
    }

    records.push({
      typeLabel: acceptanceTypeLabel(acceptance.acceptanceType),
      content: `说明：${acceptanceComment || "-"}`,
      result: acceptanceResultLabel(acceptance.acceptanceResult),
      submitter: acceptance.accepterName,
      time: acceptance.acceptedAt,
      attachments: [],
    });
  });

  flowDetail.value.actions.forEach((action) => {
    if (processedActions.has(action.id)) {
      return;
    }

    const parsedAction = extractAttachmentsFromContent(action.actionContent || "", repairOrderAttachments);
    let attachments = parsedAction.attachments.length > 0 ? parsedAction.attachments : parseAttachmentList(action.attachments);
    if (attachments.length === 0 && ["create", "edit_base"].includes(action.actionCode)) {
      attachments = repairOrderAttachments;
    }

    records.push({
      typeLabel: action.actionName,
      content: `说明：${parsedAction.content || "-"}`,
      result: "",
      submitter: action.operatorName,
      time: action.createdAt,
      attachments,
    });
  });

  records.sort((a, b) => new Date(b.time) - new Date(a.time));
  return records;
}

const mergedRecords = computed(() => {
  return buildMergedRecords();
});

// 查看附件
async function viewAttachments(attachments) {
  const attachmentList = parseAttachmentList(attachments);
  if (!attachmentList.length) {
    ElMessage.warning("暂无可查看附件");
    return;
  }
  currentAttachmentList.value = attachmentList;
  attachmentListVisible.value = true;
}

// 预览单个附件
async function previewAttachment(attachment) {
  if (canPreviewAttachment(attachment)) {
    await openAttachmentPreview(attachment);
    return;
  }
  if (!openAttachment(attachment)) {
    const fallbackUrl = resolveAttachmentUrl(attachment?.url);
    if (!fallbackUrl) {
      ElMessage.warning("该附件类型暂不支持预览");
      return;
    }
    window.location.href = fallbackUrl;
    return;
  }
}

// 下载附件
function downloadAttachment(attachment) {
  const url = resolveAttachmentUrl(attachment?.url);
  if (!url) {
    ElMessage.warning("附件链接无效");
    return;
  }
  
  const link = document.createElement('a');
  link.href = url;
  link.download = attachment.name || 'attachment';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  ElMessage.success("开始下载附件");
}

const route = useRoute();
const { proxy } = getCurrentInstance();
const queryParams = ref(newQuery());
const form = ref(newForm());

const rules = {
  targetLevel: [{ required: true, message: "请选择对象层级", trigger: "change" }],
  projectId: [{ required: true, message: "请选择项目", trigger: "change" }],
  abnormalStage: [{ required: true, message: "请选择异常环节", trigger: "change" }],
  abnormalDesc: [{ required: true, message: "请输入异常描述", trigger: "blur" }],
  responsibleDeptId: [{ required: true, message: "请选择责任部门", trigger: "change" }],
};

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    repairNo: undefined,
    abnormalStage: undefined,
    status: undefined,
    currentNode: undefined,
  };
}

function newForm() {
  return {
    id: undefined,
    repairNo: undefined,
    targetLevel: 1,
    projectId: undefined,
    moldId: undefined,
    partId: undefined,
    abnormalStage: 1,
    abnormalType: undefined,
    abnormalDesc: undefined,
    evidenceFiles: undefined,
    priority: 1,
    repairLevel: 1,
    responsibleDeptId: undefined,
    responsibleUserId: undefined,
    assistDeptIds: [],
    planDeadline: undefined,
    remark: undefined,
  };
}

function newFlowDetail() {
  return {
    repairOrder: {},
    plans: [],
    reviews: [],
    progressList: [],
    acceptances: [],
    actions: [],
    availableActions: [],
  };
}

function dataOf(response) {
  return response?.data ?? response?.result ?? response ?? {};
}

function num(value) {
  if (value === undefined || value === null || value === "") {
    return undefined;
  }
  const parsed = Number(value);
  return Number.isNaN(parsed) ? undefined : parsed;
}

function parseDeptIds(value) {
  const list = Array.isArray(value) ? value : String(value || "").split(",");
  return list
    .map((item) => num(item))
    .filter((item, index, array) => item !== undefined && array.indexOf(item) === index);
}

function mergeDefined(base, extra) {
  const next = { ...base };
  Object.keys(extra || {}).forEach((key) => {
    if (extra[key] !== undefined && extra[key] !== null && extra[key] !== "") {
      next[key] = extra[key];
    }
  });
  return next;
}

function dateTimeText(value) {
  return value ? parseTime(value, "{y}-{m}-{d} {h}:{i}:{s}") : "-";
}

function normalizeStatusValue(value, currentNode) {
  const status = num(value);
  if (status === undefined) {
    return undefined;
  }
  if (status === 5) {
    return currentNode === "archive" ? 5 : 3;
  }
  if (status === 6) {
    return currentNode === "closed" ? 6 : 4;
  }
  return (
    {
      1: 1,
      2: 2,
      3: 3,
      4: currentNode === "acceptance" ? 4 : 3,
      7: 3,
      8: 5,
      9: 5,
      10: 6,
    }[status] ?? status
  );
}

function normalizeActionStatus(value, actionCode, target) {
  const status = num(value);
  if (status === undefined) {
    return undefined;
  }
  if (actionCode === "close" && target === "to") {
    return 6;
  }
  if (actionCode === "acceptance" && target === "to") {
    return [3, 7].includes(status) ? 3 : 5;
  }
  if (actionCode === "acceptance" && target === "from") {
    return 4;
  }
  if (actionCode === "approve" && target === "to") {
    return status === 1 ? 1 : 3;
  }
  if (actionCode === "approve" && target === "from") {
    return 2;
  }
  if (actionCode === "submit_acceptance") {
    return target === "to" ? 4 : 3;
  }
  if (["progress", "submit_plan", "review_plan"].includes(actionCode)) {
    return 3;
  }
  if (status === 10) {
    return 6;
  }
  if (status === 9 || status === 8 || actionCode === "complete") {
    return 5;
  }
  if (status === 7) {
    return 3;
  }
  if (status === 6) {
    return 4;
  }
  if (status === 5) {
    return 3;
  }
  if (status === 4 || status === 3) {
    return 3;
  }
  if (target === "to" && actionCode === "approve" && status === 1) {
    return 1;
  }
  return status;
}

function normalizeOrder(source = {}) {
  const projectId = num(source.projectId ?? source.project_id);
  const moldId = num(source.moldId ?? source.mold_id);
  const partId = num(source.partId ?? source.part_id);
  const targetLevel = num(source.targetLevel ?? source.target_level);
  const currentNode = source.currentNode ?? source.current_node;
  return {
    id: num(source.id),
    repairNo: source.repairNo ?? source.repair_no,
    targetLevel: targetLevel ?? (partId ? 3 : moldId ? 2 : projectId ? 1 : undefined),
    projectId,
    moldId,
    partId,
    abnormalStage: num(source.abnormalStage ?? source.abnormal_stage),
    abnormalType: source.abnormalType ?? source.abnormal_type,
    abnormalDesc: source.abnormalDesc ?? source.abnormal_desc,
    evidenceFiles: source.evidenceFiles ?? source.evidence_files,
    priority: num(source.priority),
    repairLevel: num(source.repairLevel ?? source.repair_level),
    // 直接使用原始状态值，避免错误调整
    status: num(source.status),
    currentNode,
    designChangeImpactFlag: num(source.designChangeImpactFlag ?? source.design_change_impact_flag),
    designChangeImpactNote: source.designChangeImpactNote ?? source.design_change_impact_note,
    projectDisplay: source.projectDisplay,
    moldDisplay: source.moldDisplay,
    partDisplay: source.partDisplay,
    responsibleDeptId: num(source.responsibleDeptId ?? source.responsible_dept_id),
    responsibleUserId: num(source.responsibleUserId ?? source.responsible_user_id),
    responsibleDeptName: source.responsibleDeptName,
    responsibleUserName: source.responsibleUserName,
    assistDeptIds: parseDeptIds(source.assistDeptIds ?? source.assist_dept_ids),
    planDeadline: source.planDeadline ?? source.plan_deadline,
    remark: source.remark,
  };
}

function normalizeFlow(source = {}) {
  return {
    repairOrder: normalizeOrder(source.repairOrder ?? source.repair_order ?? {}),
    plans: source.plans ?? [],
    reviews: (source.reviews ?? []).map((item) => ({
      ...item,
      reviewType: num(item?.reviewType ?? item?.review_type),
      reviewNode: item?.reviewNode ?? item?.review_node,
      reviewResult: num(item?.reviewResult ?? item?.review_result),
      reviewComment: item?.reviewComment ?? item?.review_comment,
      reviewerName: item?.reviewerName ?? item?.reviewer_name,
      reviewedAt: item?.reviewedAt ?? item?.reviewed_at,
    })),
    progressList: source.progressList ?? source.progress_list ?? [],
    acceptances: (source.acceptances ?? []).map((item) => ({
      ...item,
      acceptanceType: num(item?.acceptanceType ?? item?.acceptance_type),
      acceptanceResult: num(item?.acceptanceResult ?? item?.acceptance_result),
      acceptanceComment: item?.acceptanceComment ?? item?.acceptance_comment,
      accepterName: item?.accepterName ?? item?.accepter_name,
      acceptedAt: item?.acceptedAt ?? item?.accepted_at,
    })),
    actions: (source.actions ?? []).map((item) => ({
      ...item,
      actionCode: item?.actionCode ?? item?.action_code,
      // 直接使用原始状态值，避免错误调整
      fromStatus: num(item?.fromStatus ?? item?.from_status),
      toStatus: num(item?.toStatus ?? item?.to_status),
      actionContent: item?.actionContent ?? item?.action_content,
      attachments: item?.attachments,
      operatorName: item?.operatorName ?? item?.operator_name,
      createdAt: item?.createdAt ?? item?.created_at,
    })),
    availableActions: source.availableActions ?? source.available_actions ?? [],
  };
}

function targetLevelLabel(value) {
  return targetLevelOptions.find((item) => item.value === Number(value))?.label || "-";
}

function abnormalStageLabel(value) {
  return abnormalStageOptions.find((item) => item.value === Number(value))?.label || "-";
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === Number(value))?.label || "";
}

function repairLevelLabel(value) {
  return repairLevelOptions.find((item) => item.value === Number(value))?.label || "-";
}

function currentNodeLabel(value) {
  return currentNodeOptions.find((item) => item.value === value)?.label || value || "-";
}

function deriveFlowType(order = {}) {
  if (order.flowType) {
    return order.flowType;
  }
  const abnormalStage = Number(order.abnormalStage);
  const repairLevel = Number(order.repairLevel || 1);
  const mapping = {
    1: "design",
    2: "purchase",
    3: repairLevel === 1 ? "machining_simple" : "machining_complex",
    4: "assembly",
    5: "trial",
    6: "process_improvement",
  };
  return mapping[abnormalStage] || "generic";
}

function flowBranchLabel(order = {}) {
  const flowType = deriveFlowType(order);
  return (
    {
      design: "设计异常流程",
      purchase: "采购异常流程",
      machining_simple: "加工异常流程-简单",
      machining_complex: "加工异常流程-复杂",
      assembly: "组装异常流程",
      trial: "试模异常流程",
      process_improvement: "工艺改善流程",
      generic: "通用整修流程",
    }[flowType] || "通用整修流程"
  );
}

function processStepLabel(order = {}) {
  const flowType = deriveFlowType(order);
  return (
    {
      design: "设计整改",
      purchase: "采购整改",
      machining_simple: "加工整改-简单",
      machining_complex: "加工整改-复杂",
      assembly: "组装整改",
      trial: "试模整改",
      process_improvement: "工艺改善整改",
      generic: "整改处理",
    }[flowType] || "整改处理"
  );
}

function reachedStatusSet(actions = [], currentStatus) {
  const reached = new Set(
    (actions || [])
      .map((item) => Number(item?.toStatus))
      .filter((status) => !Number.isNaN(status) && status > 0)
  );
  const normalizedCurrentStatus = Number(currentStatus);
  if (!Number.isNaN(normalizedCurrentStatus) && normalizedCurrentStatus > 0) {
    reached.add(normalizedCurrentStatus);
  }
  return reached;
}

function flowStepState(status, currentStatus, actions = []) {
  const normalizedStatus = Number(status);
  const normalizedCurrentStatus = Number(currentStatus);
  const reached = reachedStatusSet(actions, currentStatus);
  if (normalizedCurrentStatus === normalizedStatus) {
    return "current";
  }
  if (reached.has(normalizedStatus)) {
    return "done";
  }
  return "pending";
}

function flowEventForStep(stepKey, flowDetail = {}) {
  const reviews = flowDetail?.reviews ?? [];
  const acceptances = flowDetail?.acceptances ?? [];
  const actions = flowDetail?.actions ?? [];
  const approvalReview = reviews.find((item) => item.reviewNode === "approve" || item.reviewType === 1);
  const acceptanceReview = acceptances.find((item) => item.acceptanceType === 1 || item.acceptanceType === 2);
  const approvalAction = actions.find((item) => item.actionCode === "approve");
  const acceptanceAction = actions.find((item) => item.actionCode === "acceptance");

  if (stepKey === "approve" && (approvalReview?.reviewResult === 3 || approvalAction?.toStatus === 1)) {
    return {
      eventType: "danger",
      eventLabel: "已驳回",
      eventNote: approvalReview?.reviewComment || approvalAction?.actionContent || "提交审批已驳回，已退回草稿修改",
    };
  }
  if (stepKey === "acceptance" && (acceptanceReview?.acceptanceResult === 2 || acceptanceAction?.toStatus === 3)) {
    return {
      eventType: "danger",
      eventLabel: "已驳回",
      eventNote: acceptanceReview?.acceptanceComment || acceptanceAction?.actionContent || "验收已驳回，请补充整改后再次提交",
    };
  }
  return {};
}

function buildFlowSteps(order = {}, flowDetail = {}) {
  const currentStatus = Number(order.status);
  const actions = flowDetail?.actions ?? [];
  return [
    { key: "draft", status: 1, label: "草稿", note: "创建并维护基础信息" },
    { key: "approve", status: 2, label: "提交审批", note: "进入单据审批" },
    { key: "plan_submit", status: 3, label: "方案提报", note: "提交整改方案" },
    { key: "plan_review", status: 4, label: "方案评审", note: "评审通过后进入整改" },
    { key: "process", status: 5, label: processStepLabel(order), note: "执行整改并上报进展" },
    { key: "acceptance", status: 6, label: "待验收", note: "提交整改结果验收" },
    { key: "returned", status: 7, label: "验收退回", note: "退回后补充方案或继续整改" },
    { key: "close_confirm", status: 8, label: "待闭环确认", note: "闭环确认与归档准备" },
    { key: "completed", status: 9, label: "已完成", note: "流程归档完成" },
  ].map((step) => ({
    ...step,
    state: flowStepState(step.status, currentStatus, actions),
    ...flowEventForStep(step.key, flowDetail),
  }));
}

function isFlowLineActive(index, order = {}, flowDetail = {}) {
  const steps = buildFlowSteps(order, flowDetail);
  return ["done", "current"].includes(steps[index + 1]?.state);
}

function buildBusinessFlowEventForStep(stepKey, flowDetail = {}) {
  const reviews = flowDetail?.reviews ?? [];
  const acceptances = flowDetail?.acceptances ?? [];
  const actions = flowDetail?.actions ?? [];
  const approvalReview = reviews.find((item) => item.reviewNode === "approve" || item.reviewType === 1);
  const acceptanceReview = acceptances.find((item) => item.acceptanceType === 1 || item.acceptanceType === 2);
  const approvalAction = actions.find((item) => item.actionCode === "approve");
  const acceptanceAction = actions.find((item) => item.actionCode === "acceptance");

  if (stepKey === "approve" && (approvalReview?.reviewResult === 3 || approvalAction?.toStatus === 1)) {
    return {
      eventType: "danger",
      eventLabel: "已驳回",
      eventNote: approvalReview?.reviewComment || approvalAction?.actionContent || "提交审批已驳回，已退回草稿修改",
    };
  }

  if (stepKey === "acceptance" && (acceptanceReview?.acceptanceResult === 2 || acceptanceAction?.toStatus === 3)) {
    return {
      eventType: "danger",
      eventLabel: "已驳回",
      eventNote: acceptanceReview?.acceptanceComment || acceptanceAction?.actionContent || "验收已驳回，请补充整改后再次提交",
    };
  }

  return {};
}

function buildBusinessFlowSteps(order = {}, flowDetail = {}) {
  const currentStatus = Number(order.status);
  const actions = flowDetail?.actions ?? [];
  return [
    { key: "draft", status: 1, label: "草稿", note: "填写异常信息并发起审批" },
    { key: "approve", status: 2, label: "待审批", note: "审批通过后直接进入整改处理" },
    { key: "process", status: 3, label: "整改中", note: `${processStepLabel(order)}负责整改并上报进展` },
    { key: "acceptance", status: 4, label: "待验收", note: "整改完成后提交验收" },
    { key: "completed", status: 5, label: "已完成", note: "验收通过后自动完结" },
  ].map((step) => {
    const eventMeta = buildBusinessFlowEventForStep(step.key, flowDetail);
    let state = flowStepState(step.status, currentStatus, actions);

    // After an acceptance rejection, keep the node dimmed until it is submitted again.
    if (step.key === "acceptance" && eventMeta.eventLabel && order.currentNode !== "acceptance" && currentStatus !== 5) {
      state = "pending";
    }

    // Auto-archived completion should render as a completed terminal step, not a blue current step.
    if (step.key === "completed" && currentStatus === 5) {
      state = "done";
    }

    return {
      ...step,
      state,
      ...eventMeta,
    };
  });
}

function isBusinessFlowLineActive(index, order = {}, flowDetail = {}) {
  const steps = buildBusinessFlowSteps(order, flowDetail);
  return ["done", "current"].includes(steps[index + 1]?.state);
}

function statusTag(value) {
  return (
    {
      1: "info",
      2: "warning",
      3: "primary",
      4: "warning",
      5: "success",
      6: "danger",
    }[Number(value)] ?? "info"
  );
}

function planReviewStatusLabel(value) {
  return { 1: "待评审", 2: "已通过", 3: "已退回" }[Number(value)] || "-";
}

function reviewTypeLabel(value) {
  return { 1: "单据审批", 2: "方案评审", 3: "闭环评审" }[Number(value)] || "-";
}

function reviewResultLabel(value) {
  return { 1: "通过", 2: "退回", 3: "驳回" }[Number(value)] || "-";
}

function acceptanceTypeLabel(value) {
  return { 1: "过程验收", 2: "最终验收" }[Number(value)] || "-";
}

function acceptanceResultLabel(value) {
  return { 1: "通过", 2: "退回" }[Number(value)] || "-";
}

function projectLabel(item) {
  return [item?.projectNo ?? item?.project_no, item?.projectName ?? item?.project_name].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function moldLabel(item) {
  return [item?.moldNo ?? item?.mold_no, item?.moldName ?? item?.mold_name].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function partLabel(item) {
  return [item?.partNo ?? item?.part_no, item?.partName ?? item?.part_name].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function userLabel(item) {
  return [item?.nickName ?? item?.nick_name, item?.userName ?? item?.user_name].filter(Boolean).join(" / ");
}

async function loadProjectOptions() {
  const response = await listProject({ pageNum: 1, pageSize: 1000 });
  projectOptions.value = response?.rows ?? [];
}

async function loadDeptOptions() {
  const response = await listDept({ status: "0" });
  deptOptions.value = proxy?.handleTree ? proxy.handleTree(response?.data ?? [], "deptId") : response?.data ?? [];
}

async function loadMoldOptions(projectId = form.value.projectId) {
  moldOptions.value = [];
  if (!projectId) {
    return;
  }
  const response = await listMold({ pageNum: 1, pageSize: 1000, projectId });
  moldOptions.value = response?.rows ?? [];
}

async function loadPartOptions(moldId = form.value.moldId) {
  partOptions.value = [];
  if (!moldId) {
    return;
  }
  const response = await listPart({ pageNum: 1, pageSize: 1000, moldId });
  partOptions.value = response?.rows ?? [];
}

async function loadResponsibleUserOptions(deptId = form.value.responsibleDeptId) {
  responsibleUserOptions.value = [];
  if (!deptId) {
    return;
  }
  const response = await listUser({ pageNum: 1, pageSize: 1000, deptId, status: "0" });
  responsibleUserOptions.value = response?.rows ?? [];
}

async function ensureContext(projectId = form.value.projectId, moldId = form.value.moldId, deptId = form.value.responsibleDeptId) {
  await Promise.all([loadProjectOptions(), loadDeptOptions()]);
  if (projectId) {
    await loadMoldOptions(projectId);
  }
  if (moldId) {
    await loadPartOptions(moldId);
  }
  if (deptId) {
    await loadResponsibleUserOptions(deptId);
  }
}

function handleTargetLevelChange(value) {
  const level = Number(value);
  if (level === 1) {
    form.value.moldId = undefined;
    form.value.partId = undefined;
  }
  if (level === 2) {
    form.value.partId = undefined;
  }
}

async function handleProjectChange(value) {
  form.value.projectId = num(value);
  form.value.moldId = undefined;
  form.value.partId = undefined;
  await loadMoldOptions(form.value.projectId);
}

async function handleMoldChange(value) {
  form.value.moldId = num(value);
  form.value.partId = undefined;
  await loadPartOptions(form.value.moldId);
}

async function handleResponsibleDeptChange(value) {
  form.value.responsibleDeptId = num(value);
  form.value.responsibleUserId = undefined;
  await loadResponsibleUserOptions(form.value.responsibleDeptId);
}

async function getList() {
  loading.value = true;
  try {
    const response = await listRepair(queryParams.value);
    repairList.value = (response?.rows ?? []).map((item) => normalizeOrder(item));
    total.value = response?.total ?? 0;
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  queryRef.value?.resetFields();
  queryParams.value = newQuery();
  // 确保重置时清除所有过滤条件，让超级管理员能看到所有整修单
  queryParams.value.status = undefined;
  queryParams.value.currentNode = undefined;
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  repairRef.value?.resetFields();
  form.value = newForm();
  moldOptions.value = [];
  partOptions.value = [];
  responsibleUserOptions.value = [];
}

async function handleAdd() {
  resetForm();
  await ensureContext();
  open.value = true;
  title.value = "新增整修单";
}

async function handleUpdate(row) {
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择需要修改的整修单");
    return;
  }
  resetForm();
  const pickedRow = row || repairList.value.find((item) => String(item.id) === String(id));
  const rowData = normalizeOrder(pickedRow || {});
  const detail = normalizeOrder(dataOf(await getRepair(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  handleTargetLevelChange(form.value.targetLevel);
  await ensureContext(form.value.projectId, form.value.moldId, form.value.responsibleDeptId);
  open.value = true;
  title.value = "修改整修单";
}

function buildSubmitPayload() {
  return {
    id: form.value.id,
    repairNo: form.value.repairNo,
    targetLevel: num(form.value.targetLevel),
    projectId: num(form.value.projectId),
    moldId: num(form.value.moldId),
    partId: num(form.value.partId),
    abnormalStage: num(form.value.abnormalStage),
    abnormalType: form.value.abnormalType,
    abnormalDesc: form.value.abnormalDesc,
    evidenceFiles: form.value.evidenceFiles,
    priority: num(form.value.priority),
    repairLevel: num(form.value.repairLevel),
    responsibleDeptId: num(form.value.responsibleDeptId),
    responsibleUserId: num(form.value.responsibleUserId),
    assistDeptIds: parseDeptIds(form.value.assistDeptIds).join(",") || undefined,
    planDeadline: form.value.planDeadline,
    remark: form.value.remark,
  };
}

function submitForm() {
  repairRef.value?.validate(async (valid) => {
    if (!valid) {
      return;
    }
    const payload = buildSubmitPayload();
    const request = payload.id ? updateRepair : addRepair;
    await request(payload);
    ElMessage.success(payload.id ? "修改成功" : "新增成功");
    open.value = false;
    await getList();
  });
}

function cancel() {
  open.value = false;
  resetForm();
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  if (!value) {
    ElMessage.warning("请选择需要删除的整修单");
    return;
  }
  ElMessageBox.confirm("确认删除选中的整修单吗？", "提示", { type: "warning" })
    .then(() => delRepair(value))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

async function handleDetail(row) {
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择需要查看的整修单");
    return;
  }
  const response = await getRepairFlow(id);
  flowDetail.value = normalizeFlow(dataOf(response));
  detailOrder.value = flowDetail.value.repairOrder || {};
  detailOpen.value = true;
  activeTab.value = "plan";
}

async function refreshDetail() {
  if (!detailOrder.value?.id) {
    return;
  }
  const response = await getRepairFlow(detailOrder.value.id);
  flowDetail.value = normalizeFlow(dataOf(response));
  detailOrder.value = flowDetail.value.repairOrder || {};
}

function canDo(action) {
  const status = Number(detailOrder.value?.status);
  switch (action) {
    case "submit":
      return status === 1;
    case "approve":
      return status === 2;
    case "submitPlan":
      return false;
    case "planReview":
      return false;
    case "progress":
      return status === 3;
    case "submitAcceptance":
      return status === 3;
    case "acceptanceReview":
      return status === 4;
    case "complete":
      return false;
    case "close":
      return ![5, 6].includes(status);
    default:
      return false;
  }
}

async function askInput(titleText, inputLabel, inputValue = "") {
  try {
    const { value } = await ElMessageBox.prompt(inputLabel, titleText, {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      inputType: "textarea",
      inputValue,
    });
    return value;
  } catch {
    return undefined;
  }
}



async function handleSubmitAction() {
  submitApprovalForm.value = {
    comment: '',
    attachments: []
  };
  submitDialogVisible.value = true;
}

async function submitRepairApproval() {
  if (!submitApprovalForm.value.comment) {
    ElMessage.warning("请输入提交说明");
    return;
  }
  
  // 处理附件，确保是数组格式
  let attachments = [];
  if (submitApprovalForm.value.attachments) {
    if (typeof submitApprovalForm.value.attachments === 'string') {
      // 如果是字符串，转换为数组
      const attachmentUrls = submitApprovalForm.value.attachments.split(',');
      attachments = attachmentUrls.map(url => {
        const fileName = url.substring(url.lastIndexOf('/') + 1);
        return { name: fileName, url: url };
      });
    } else if (Array.isArray(submitApprovalForm.value.attachments)) {
      // 如果已经是数组，直接使用
      attachments = submitApprovalForm.value.attachments;
    }
  }
  
  await submitRepair(detailOrder.value.id, { 
    comment: submitApprovalForm.value.comment,
    attachments: attachments
  });
  ElMessage.success("已提交审批");
  
  // 添加提交审批的通知
  addNotification(
    "提交审批成功",
    `您已成功提交了整修单 ${detailOrder.value.repairNo} 的审批`,
    { repairOrderId: detailOrder.value.id }
  );
  
  // 检查用户角色，如果是超级管理员，添加待审批通知
  const isAdmin = userStore.roles.includes('admin') || userStore.roles.includes('ROLE_ADMIN');
  if (isAdmin) {
    // 模拟为超级管理员生成待审批通知
    setTimeout(() => {
      addNotification(
        "待审批通知",
        `${userStore.name}提交了一条整修单 ${detailOrder.value.repairNo}，需要您审批`,
        { repairOrderId: detailOrder.value.id }
      );
    }, 1000);
  }
  
  submitDialogVisible.value = false;
  await refreshDetail();
  await getList();
}

async function handleApproveAction(passed) {
  const comment = await askInput(passed ? "审批通过" : "审批驳回", "请输入审批意见");
  if (comment === undefined) {
    return;
  }
  await approveRepair(detailOrder.value.id, { passed, comment });
  ElMessage.success("审批处理成功");
  
  // 添加审批结果的通知
  addNotification(
    passed ? "审批通过" : "审批驳回",
    `您已${passed ? "通过" : "驳回"}了整修单 ${detailOrder.value.repairNo} 的审批`,
    { repairOrderId: detailOrder.value.id }
  );
  
  // 添加给责任人的通知
  if (passed) {
    addNotification(
      "审批通过通知",
      `您的整修单 ${detailOrder.value.repairNo} 已通过审批`,
      { repairOrderId: detailOrder.value.id }
    );
  } else {
    addNotification(
      "审批退回通知",
      `您的整修单 ${detailOrder.value.repairNo} 审批被退回，请查看并修改`,
      { repairOrderId: detailOrder.value.id }
    );
  }
  
  await refreshDetail();
  await getList();
}

async function handleSubmitPlan() {
  const planTitle = await askInput("提报方案", "请输入方案标题");
  if (!planTitle) {
    return;
  }
  const planContent = await askInput("提报方案", "请输入方案内容");
  if (!planContent) {
    return;
  }
  await submitRepairPlan(detailOrder.value.id, {
    planTitle,
    planContent,
    needReschedule: 0,
    scheduleImpactLevel: 1,
  });
  ElMessage.success("方案提报成功");
  
  // 添加方案提报的通知
  addNotification(
    "方案提报成功",
    `您已成功提报了整修单 ${detailOrder.value.repairNo} 的整改方案`,
    { repairOrderId: detailOrder.value.id }
  );
  
  await refreshDetail();
  await getList();
}

async function handlePlanReviewAction(passed) {
  const comment = await askInput(passed ? "方案通过" : "方案退回", "请输入评审意见");
  if (comment === undefined) {
    return;
  }
  await reviewRepairPlan(detailOrder.value.id, { passed, comment });
  ElMessage.success("方案评审成功");
  
  // 添加方案评审的通知
  addNotification(
    passed ? "方案通过" : "方案退回",
    `您已${passed ? "通过" : "退回"}了整修单 ${detailOrder.value.repairNo} 的整改方案`,
    { repairOrderId: detailOrder.value.id }
  );
  
  await refreshDetail();
  await getList();
}

async function handleAddProgress() {
  progressForm.value = {
    actionDesc: '',
    attachments: []
  };
  progressDialogVisible.value = true;
}

async function submitProgress() {
  if (!progressForm.value.actionDesc) {
    ElMessage.warning("请输入进展描述");
    return;
  }

  let attachments = [];
  if (progressForm.value.attachments) {
    if (typeof progressForm.value.attachments === 'string') {
      const attachmentUrls = progressForm.value.attachments.split(',');
      attachments = attachmentUrls.map(url => {
        const fileName = url.substring(url.lastIndexOf('/') + 1);
        return { name: fileName, url: url };
      });
    } else if (Array.isArray(progressForm.value.attachments)) {
      attachments = progressForm.value.attachments;
    }
  }

  await addRepairProgress(detailOrder.value.id, {
    actionDesc: progressForm.value.actionDesc,
    progressStage: detailOrder.value.currentNode,
    attachments: attachments,
  });
  ElMessage.success("进展上报成功");

  addNotification(
    "进展上报成功",
    `您已成功上报了整修单 ${detailOrder.value.repairNo} 的进展`,
    { repairOrderId: detailOrder.value.id }
  );

  progressDialogVisible.value = false;
  await refreshDetail();
}

async function handleSubmitAcceptanceAction() {
  const comment = await askInput("提交验收", "请输入验收申请说明");
  if (comment === undefined) {
    return;
  }
  await submitRepairAcceptance(detailOrder.value.id, { comment });
  ElMessage.success("已提交验收");
  
  // 添加提交验收的通知
  addNotification(
    "提交验收成功",
    `您已成功提交了整修单 ${detailOrder.value.repairNo} 的验收申请`,
    { repairOrderId: detailOrder.value.id }
  );
  
  // 添加待验收通知
  addNotification(
    "待验收通知",
    `有一条整修单 ${detailOrder.value.repairNo} 需要您验收`,
    { repairOrderId: detailOrder.value.id }
  );
  
  await refreshDetail();
  await getList();
}

async function handleAcceptanceReviewAction(passed) {
  const comment = await askInput(passed ? "验收通过" : "验收退回", "请输入验收意见");
  if (comment === undefined) {
    return;
  }
  await reviewRepairAcceptance(detailOrder.value.id, {
    acceptanceType: 1,
    passed,
    comment,
  });
  ElMessage.success("验收处理成功");
  
  // 添加验收评审的通知
  addNotification(
    passed ? "验收通过" : "验收退回",
    `您已${passed ? "通过" : "退回"}了整修单 ${detailOrder.value.repairNo} 的验收`,
    { repairOrderId: detailOrder.value.id }
  );
  
  // 添加给提交人的通知
  if (!passed) {
    addNotification(
      "验收退回通知",
      `您的整修单 ${detailOrder.value.repairNo} 验收被退回，请查看并修改`,
      { repairOrderId: detailOrder.value.id }
    );
  } else {
    addNotification(
      "验收通过通知",
      `您的整修单 ${detailOrder.value.repairNo} 已通过验收`,
      { repairOrderId: detailOrder.value.id }
    );
  }
  
  await refreshDetail();
  await getList();
}

async function handleCompleteAction() {
  const comment = await askInput("闭环完成", "请输入闭环说明");
  if (comment === undefined) {
    return;
  }
  await completeRepair(detailOrder.value.id, { comment });
  ElMessage.success("整修单已完成");
  
  // 添加闭环完成的通知
  addNotification(
    "闭环完成",
    `您已成功完成了整修单 ${detailOrder.value.repairNo} 的闭环`,
    { repairOrderId: detailOrder.value.id }
  );
  
  await refreshDetail();
  await getList();
}

async function handleCloseAction() {
  const reason = await askInput("关闭整修单", "请输入关闭原因");
  if (!reason) {
    return;
  }
  await closeRepair(detailOrder.value.id, { reason });
  ElMessage.success("整修单已关闭");
  
  // 添加关闭整修单的通知
  addNotification(
    "整修单已关闭",
    `您已成功关闭了整修单 ${detailOrder.value.repairNo}`,
    { repairOrderId: detailOrder.value.id }
  );
  
  await refreshDetail();
  await getList();
}

// 通知相关函数
function addNotification(title, content, data) {
  const id = notificationId++;
  notifications.value.push({
    id,
    title,
    content,
    time: new Date().toLocaleString(),
    data
  });
  
  // 限制最多显示2条通知
  if (notifications.value.length > 2) {
    // 移除最旧的通知
    notifications.value.shift();
  }
  
  // 30秒后自动移除通知
  setTimeout(() => {
    notifications.value = notifications.value.filter(n => n.id !== id);
  }, 30000);
}

function handleNotificationClick(notification) {
  // 点击通知后跳转到整修单流程详情
  if (notification.data && notification.data.repairOrderId) {
    handleDetail({ id: notification.data.repairOrderId });
  }
  // 移除点击的通知
  removeNotification(notification.id);
}

function removeNotification(id) {
  // 手动移除通知
  notifications.value = notifications.value.filter(n => n.id !== id);
}

// 接收通知（实际项目中应该从后端获取）
function simulateNotifications() {
  // 实际项目中，应该通过WebSocket或定时轮询从后端获取通知
  // 这里不再模拟生成通知，只保留实际流程中的通知
  // 当有实际的审批、验收等操作时，会通过addNotification函数添加通知
}

function applyRouteQuery() {
  queryParams.value = {
    ...newQuery(),
    repairNo: route.query.repairNo ? String(route.query.repairNo) : undefined,
    status: num(route.query.status),
  };
}

watch(
  () => route.query.t ?? route.query.repairNo,
  (newValue, oldValue) => {
    // 只有当值真正变化时才执行，避免组件加载时立即执行
    if (newValue !== oldValue) {
      applyRouteQuery();
      getList();
    }
  }
);

onMounted(() => {
  // 无论是否有路由参数，都加载整修单列表数据
  getList();
  // 模拟接收通知
  simulateNotifications();
});
</script>

<style scoped>
.mb12 {
  margin-bottom: 12px;
}

.repair-flow-panel {
  padding: 16px;
  border: 1px solid var(--el-border-color);
  border-radius: 10px;
  background: var(--el-fill-color-blank);
}

.repair-flow-panel__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.repair-flow-panel__title {
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.repair-flow-panel__subtitle {
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.repair-flow-track {
  display: flex;
  align-items: center;
  gap: 10px;
  overflow-x: auto;
  padding-bottom: 6px;
}

.repair-flow-step {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 188px;
  min-width: 188px;
  height: 80px;
  min-height: 80px;
  padding: 12px 14px;
  border: 1px solid var(--el-border-color);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.02);
  transition: all 0.2s ease;
}

.repair-flow-step__body {
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  height: 100%;
}

.repair-flow-step__note {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.35;
  color: var(--el-text-color-secondary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.repair-flow-step__node {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 999px;
  border: 1px solid var(--el-border-color);
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
  font-size: 13px;
  font-weight: 700;
  flex-shrink: 0;
}

.repair-flow-step__body {
  min-width: 0;
}

.repair-flow-step__head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.repair-flow-step__name {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.2;
}

.repair-flow-step__flag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 1px 8px;
  border-radius: 999px;
  font-size: 11px;
  line-height: 18px;
  white-space: nowrap;
  border: 1px solid transparent;
}

.repair-flow-step__flag.is-danger {
  color: var(--el-color-danger);
  border-color: color-mix(in srgb, var(--el-color-danger) 35%, transparent);
  background: color-mix(in srgb, var(--el-color-danger) 10%, transparent);
}

.repair-flow-step__flag.is-warning {
  color: var(--el-color-warning);
  border-color: color-mix(in srgb, var(--el-color-warning) 38%, transparent);
  background: color-mix(in srgb, var(--el-color-warning) 12%, transparent);
}

.repair-flow-step__note {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.35;
  color: var(--el-text-color-secondary);
}

.repair-flow-step__line {
  width: 36px;
  height: 2px;
  border-radius: 999px;
  background: var(--el-border-color);
  flex-shrink: 0;
}

.repair-flow-step__line.is-active {
  background: var(--el-color-primary);
}

.repair-flow-step.is-done {
  border-color: color-mix(in srgb, var(--el-color-success) 45%, var(--el-border-color));
  background: color-mix(in srgb, var(--el-color-success) 12%, transparent);
}

.repair-flow-step.is-done .repair-flow-step__node {
  border-color: var(--el-color-success);
  background: var(--el-color-success);
  color: #fff;
}

.repair-flow-step.is-current {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 1px color-mix(in srgb, var(--el-color-primary) 18%, transparent);
  background: color-mix(in srgb, var(--el-color-primary) 10%, transparent);
}

.repair-flow-step.is-current .repair-flow-step__node {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary);
  color: #fff;
}

.repair-flow-step.is-pending {
  opacity: 0.72;
}

@media (max-width: 960px) {
  .repair-flow-track {
    gap: 8px;
  }

  .repair-flow-step {
    width: 164px;
    min-width: 164px;
    height: 80px;
    min-height: 80px;
  }

  .repair-flow-step__line {
    width: 24px;
  }
}

/* 通知组件样式 */
.notification-container {
  position: fixed;
  bottom: 20px;
  right: 20px;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 300px;
}

.notification-item {
  background: #ffffff;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 12px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.notification-item:hover {
  box-shadow: 0 4px 16px 0 rgba(0, 0, 0, 0.15);
  transform: translateY(-2px);
}

.notification-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.notification-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.notification-close {
  font-size: 16px;
  color: #909399;
  cursor: pointer;
  padding: 0 4px;
  line-height: 1;
}

.notification-close:hover {
  color: #606266;
}

.notification-content {
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
  line-height: 1.4;
  cursor: pointer;
}

.notification-content:hover {
  color: #409eff;
}

.notification-time {
  font-size: 12px;
  color: #909399;
  text-align: right;
}

.repair-attachment-preview-image {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 360px;
}

.repair-attachment-preview-image img {
  max-width: 100%;
  max-height: 70vh;
  object-fit: contain;
}

.repair-attachment-preview-pdf {
  width: 100%;
  height: 70vh;
  border: none;
}
</style>
