<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="设变单号" prop="changeNo">
        <el-input
          v-model="queryParams.changeNo"
          placeholder="请输入设变单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="设变名称" prop="changeName">
        <el-input
          v-model="queryParams.changeName"
          placeholder="请输入设变名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="设变类型" prop="changeType">
        <el-select v-model="queryParams.changeType" placeholder="请选择设变类型" clearable style="width: 200px">
          <el-option label="客户设变" :value="1" />
          <el-option label="内部设变" :value="2" />
          <el-option label="工艺优化" :value="3" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 200px">
          <el-option label="草稿" :value="1" />
          <el-option label="待评审" :value="2" />
          <el-option label="待确认" :value="3" />
          <el-option label="执行中" :value="4" />
          <el-option label="已完成" :value="5" />
          <el-option label="已取消" :value="6" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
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
          v-hasPermi="['designChange:apply:add']"
        >新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate"
          v-hasPermi="['designChange:apply:edit']"
        >修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['designChange:apply:remove']"
        >删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="designChangeList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="设变单号" align="center" prop="changeNo" width="150" />
      <el-table-column label="设变名称" align="center" prop="changeName" :show-overflow-tooltip="true" />
      <el-table-column label="设变类型" align="center" prop="changeType" width="100">
        <template #default="scope">
          <span v-if="scope.row.changeType === 1">客户设变</span>
          <span v-else-if="scope.row.changeType === 2">内部设变</span>
          <span v-else-if="scope.row.changeType === 3">工艺优化</span>
        </template>
      </el-table-column>
      <el-table-column label="紧急程度" align="center" prop="urgency" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.urgency === 1" type="info">普通</el-tag>
          <el-tag v-else-if="scope.row.urgency === 2" type="warning">加急</el-tag>
          <el-tag v-else-if="scope.row.urgency === 3" type="danger">特急</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="预估费用" align="center" prop="estimatedCost" width="120" />
      <el-table-column label="申请人" align="center" prop="applicantName" width="100" />
      <el-table-column label="申请日期" align="center" prop="applyDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.applyDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 1" type="info">草稿</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="warning">待评审</el-tag>
          <el-tag v-else-if="scope.row.status === 3">待确认</el-tag>
          <el-tag v-else-if="scope.row.status === 4" type="primary">执行中</el-tag>
          <el-tag v-else-if="scope.row.status === 5" type="success">已完成</el-tag>
          <el-tag v-else-if="scope.row.status === 6" type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="250" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="查看明细" placement="top">
            <el-button link type="primary" icon="List" @click="handleDetail(scope.row)" v-hasPermi="['designChange:apply:query']"></el-button>
          </el-tooltip>
          <el-tooltip content="提交评审" placement="top" v-if="scope.row.status === 1">
            <el-button link type="primary" icon="Promotion" @click="handleSubmit(scope.row)" v-hasPermi="['designChange:apply:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="评审" placement="top" v-if="scope.row.status === 2">
            <el-button link type="primary" icon="DocumentChecked" @click="handleReview(scope.row)" v-hasPermi="['designChange:apply:review']"></el-button>
          </el-tooltip>
          <el-tooltip content="确认" placement="top" v-if="scope.row.status === 3">
            <el-button link type="primary" icon="CircleCheck" @click="handleConfirm(scope.row)" v-hasPermi="['designChange:apply:confirm']"></el-button>
          </el-tooltip>
          <el-tooltip content="修改" placement="top" v-if="scope.row.status === 1">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['designChange:apply:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 1">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['designChange:apply:remove']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="designChangeRef" :model="form" :rules="rules" label-width="120px">
        <el-row>
          <el-col :span="12">
            <el-form-item label="设变单号" prop="changeNo">
              <el-input
                v-model="form.changeNo"
                :placeholder="form.id ? '系统生成设变单号' : '保存后自动生成'"
                disabled
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设变名称" prop="changeName">
              <el-input v-model="form.changeName" placeholder="请输入设变名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="关联合同" prop="contractId">
              <el-select v-model="form.contractId" placeholder="请选择关联合同" filterable clearable @change="handleContractChange" style="width: 100%">
                <el-option
                  v-for="item in contractOptions"
                  :key="item.id"
                  :label="contractOptionLabel(item)"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设变类型" prop="changeType">
              <el-select v-model="form.changeType" placeholder="请选择设变类型">
                <el-option label="客户设变" :value="1" />
                <el-option label="内部设变" :value="2" />
                <el-option label="工艺优化" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="设变来源" prop="changeSource">
              <el-select v-model="form.changeSource" placeholder="请选择设变来源">
                <el-option label="客户要求" value="客户要求" />
                <el-option label="设计问题" value="设计问题" />
                <el-option label="工艺问题" value="工艺问题" />
                <el-option label="成本优化" value="成本优化" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="紧急程度" prop="urgency">
              <el-select v-model="form.urgency" placeholder="请选择紧急程度">
                <el-option label="普通" :value="1" />
                <el-option label="加急" :value="2" />
                <el-option label="特急" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="预估费用" prop="estimatedCost">
              <el-input-number v-model="form.estimatedCost" :precision="2" :step="100" placeholder="请输入预估费用" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预估工期(天)" prop="estimatedDays">
              <el-input-number v-model="form.estimatedDays" :min="0" placeholder="请输入预估工期" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="费用承担" prop="feeType">
              <el-select v-model="form.feeType" placeholder="请选择费用承担">
                <el-option label="客户承担" :value="1" />
                <el-option label="公司承担" :value="2" />
                <el-option label="协商" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="申请日期" prop="applyDate">
              <el-date-picker clearable v-model="form.applyDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择申请日期" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="设变原因" prop="reason">
          <el-input v-model="form.reason" type="textarea" :rows="3" placeholder="请输入设变原因" />
        </el-form-item>
        <el-form-item label="设变内容" prop="changeContent">
          <el-input v-model="form.changeContent" type="textarea" :rows="3" placeholder="请输入设变内容描述" />
        </el-form-item>
        <el-form-item label="影响分析" prop="impactAnalysis">
          <el-input v-model="form.impactAnalysis" type="textarea" :rows="2" placeholder="请输入影响分析" />
        </el-form-item>
        <el-form-item label="设变文件" prop="fileUrl">
          <el-input v-model="form.fileUrl" placeholder="请输入设变文件地址" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="warning" icon="Warning" @click="handleAnalyzeImpact">影响分析</el-button>
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="设变影响分析" v-model="impactOpen" width="900px" append-to-body>
      <el-alert v-if="impactResult.summary?.warningMessage" :title="impactResult.summary.warningMessage" type="warning" show-icon class="mb20" />
      <el-row :gutter="20">
        <el-col :span="8">
          <el-statistic title="受影响零件数" :value="impactResult.summary?.totalParts || 0">
            <template #suffix>个</template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="受影响工单数" :value="impactResult.summary?.totalWorkOrders || 0">
            <template #suffix>个</template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="受影响工艺数" :value="impactResult.summary?.totalProcesses || 0">
            <template #suffix>个</template>
          </el-statistic>
        </el-col>
      </el-row>
      <el-divider content-position="left">受影响零件列表</el-divider>
      <el-row :gutter="20" class="mt20">
        <el-col :span="8">
          <el-statistic title="BOM" :value="impactResult.summary?.totalBoms || 0">
            <template #suffix>条</template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="采购申请" :value="impactResult.summary?.totalPurchaseRequests || 0">
            <template #suffix>条</template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="采购订单" :value="impactResult.summary?.totalPurchaseOrders || 0">
            <template #suffix>条</template>
          </el-statistic>
        </el-col>
      </el-row>
      <el-row :gutter="20" class="mt20">
        <el-col :span="8">
          <el-statistic title="排产明细" :value="impactResult.summary?.totalScheduleDetails || 0">
            <template #suffix>条</template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="整修单" :value="impactResult.summary?.totalRepairOrders || 0">
            <template #suffix>条</template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="试模交付" :value="(impactResult.summary?.totalTrialMolds || 0) + (impactResult.summary?.totalDeliveries || 0)">
            <template #suffix>条</template>
          </el-statistic>
        </el-col>
      </el-row>
      <el-divider content-position="left">建议处理动作</el-divider>
      <el-descriptions :column="1" border size="small">
        <el-descriptions-item label="BOM">{{ impactResult.suggestedActions?.bomHandlingRule?.message || '-' }}</el-descriptions-item>
        <el-descriptions-item label="采购">{{ impactResult.suggestedActions?.purchaseHandlingRule?.message || '-' }}</el-descriptions-item>
        <el-descriptions-item label="工单">{{ impactResult.suggestedActions?.workOrderHandlingRule?.message || '-' }}</el-descriptions-item>
        <el-descriptions-item label="排产">{{ impactResult.suggestedActions?.scheduleHandlingRule?.message || '-' }}</el-descriptions-item>
      </el-descriptions>
      <el-divider content-position="left">变更前后差异记录</el-divider>
      <el-table :data="impactResult.differenceRecords" border size="small" max-height="220">
        <el-table-column label="明细编号" align="center" prop="itemNo" width="120" />
        <el-table-column label="零件" align="center" prop="partName" width="160" />
        <el-table-column label="工序" align="center" prop="operationName" width="160" />
        <el-table-column label="变更前" align="center" prop="beforeContent" min-width="180" show-overflow-tooltip />
        <el-table-column label="变更后" align="center" prop="afterContent" min-width="180" show-overflow-tooltip />
      </el-table>
      <el-table :data="impactResult.affectedParts" border size="small" max-height="200">
        <el-table-column label="零件编号" align="center" prop="partNo" width="120" />
        <el-table-column label="零件名称" align="center" prop="partName" />
        <el-table-column label="状态" align="center" prop="status" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.status === 'pending'" type="info">待加工</el-tag>
            <el-tag v-else-if="scope.row.status === 'machining'" type="warning">加工中</el-tag>
            <el-tag v-else-if="scope.row.status === 'completed'" type="success">已完成</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="关联关系" align="center" prop="relation" width="100" />
      </el-table>
      <el-divider content-position="left">受影响工单列表</el-divider>
      <el-table :data="impactResult.affectedWorkOrders" border size="small" max-height="200">
        <el-table-column label="工单号" align="center" prop="orderNo" width="120" />
        <el-table-column label="零件名称" align="center" prop="partName" />
        <el-table-column label="工序名称" align="center" prop="operationName" />
        <el-table-column label="状态" align="center" prop="status" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.status === 0" type="info">待开工</el-tag>
            <el-tag v-else-if="scope.row.status === 1" type="warning">进行中</el-tag>
            <el-tag v-else-if="scope.row.status === 2" type="danger">暂停</el-tag>
            <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="进度" align="center" prop="progress" width="100">
          <template #default="scope">
            <el-progress :percentage="scope.row.progress || 0" :stroke-width="10" />
          </template>
        </el-table-column>
      </el-table>
      <el-divider content-position="left">å—å½±å“BOM</el-divider>
      <el-table :data="impactResult.affectedBoms" border size="small" max-height="180">
        <el-table-column label="BOMç¼–å·" align="center" prop="bomNo" width="140" />
        <el-table-column label="ç‰©æ–™åç§°" align="center" prop="materialName" min-width="160" />
        <el-table-column label="è§„æ ¼åž‹å·" align="center" prop="specification" min-width="140" />
        <el-table-column label="ç¼ºæ–™æ•°" align="center" prop="shortageQuantity" width="100" />
        <el-table-column label="å¤„ç†å»ºè®®" align="center" prop="handlingRule" width="120" />
      </el-table>
      <el-divider content-position="left">å—å½±å“æŽ’äº§æ˜Žç»†</el-divider>
      <el-table :data="impactResult.affectedScheduleDetails" border size="small" max-height="180">
        <el-table-column label="æŽ’äº§å•ID" align="center" prop="scheduleId" width="120" />
        <el-table-column label="æ¨¡å…·ç¼–å·" align="center" prop="moldNo" width="120" />
        <el-table-column label="é›¶ä»¶" align="center" prop="partName" min-width="140" />
        <el-table-column label="å·¥åº" align="center" prop="operationName" min-width="140" />
        <el-table-column label="çŠ¶æ€" align="center" prop="status" width="100" />
        <el-table-column label="å½±å“çŠ¶æ€" align="center" prop="impactStatus" width="140" />
      </el-table>
      <el-divider content-position="left">å—å½±å“é‡‡è´­ç”³è¯·/è®¢å•</el-divider>
      <el-table :data="[...(impactResult.affectedPurchaseRequests || []), ...(impactResult.affectedPurchaseOrders || [])]" border size="small" max-height="180">
        <el-table-column label="å•æ®ç¼–å·" align="center" min-width="140">
          <template #default="scope">
            <span>{{ scope.row.requestNo || scope.row.orderNo || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="é›¶ä»¶" align="center" prop="partName" min-width="140" />
        <el-table-column label="ç‰©æ–™" align="center" prop="materialName" min-width="160" />
        <el-table-column label="çŠ¶æ€" align="center" prop="status" width="100" />
        <el-table-column label="å½±å“çŠ¶æ€" align="center" prop="impactStatus" width="140" />
      </el-table>
      <el-divider content-position="left">å—å½±å“æ•´ä¿®/è¯•æ¨¡/äº¤ä»˜</el-divider>
      <el-table :data="[...(impactResult.affectedRepairOrders || []), ...(impactResult.affectedTrialMolds || []), ...(impactResult.affectedDeliveries || [])]" border size="small" max-height="180">
        <el-table-column label="ç¼–å·" align="center" min-width="140">
          <template #default="scope">
            <span>{{ scope.row.repairNo || scope.row.trialNo || scope.row.deliveryNo || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="å½“å‰çŠ¶æ€" align="center" min-width="120">
          <template #default="scope">
            <span>{{ scope.row.currentNode || scope.row.status || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="å½±å“çŠ¶æ€" align="center" prop="impactStatus" width="140" />
      </el-table>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="impactOpen = false">关 闭</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="设变评审" v-model="reviewOpen" width="600px" append-to-body>
      <el-form ref="reviewRef" :model="reviewForm" :rules="reviewRules" label-width="100px">
        <el-form-item label="评审结果" prop="reviewResult">
          <el-radio-group v-model="reviewForm.reviewResult">
            <el-radio :label="1">通过</el-radio>
            <el-radio :label="0">不通过</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="评审意见" prop="reviewComment">
          <el-input v-model="reviewForm.reviewComment" type="textarea" :rows="4" placeholder="请输入评审意见" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitReview">确 定</el-button>
          <el-button @click="reviewOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="设变确认" v-model="confirmOpen" width="600px" append-to-body>
      <el-form ref="confirmRef" :model="confirmForm" :rules="confirmRules" label-width="100px">
        <el-form-item label="确认结果" prop="confirmResult">
          <el-radio-group v-model="confirmForm.confirmResult">
            <el-radio :label="1">确认执行</el-radio>
            <el-radio :label="0">拒绝执行</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="确认说明" prop="confirmComment">
          <el-input v-model="confirmForm.confirmComment" type="textarea" :rows="4" placeholder="请输入确认说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitConfirm">确 定</el-button>
          <el-button @click="confirmOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="detailTitle" v-model="detailOpen" width="1100px" append-to-body>
      <el-row :gutter="10" class="mb8">
        <el-col :span="1.5">
          <el-button
            type="primary"
            plain
            icon="Plus"
            @click="handleAddItem"
            v-hasPermi="['designChange:apply:edit']"
          >新增明细</el-button>
        </el-col>
      </el-row>
      <el-table v-loading="itemLoading" :data="itemList">
        <el-table-column label="明细编号" align="center" prop="itemNo" width="120" />
        <el-table-column label="变更类型" align="center" prop="itemType" width="100">
          <template #default="scope">
            <span v-if="scope.row.itemType === 1">零件变更</span>
            <span v-else-if="scope.row.itemType === 2">工艺变更</span>
            <span v-else-if="scope.row.itemType === 3">材料变更</span>
            <span v-else>其他</span>
          </template>
        </el-table-column>
        <el-table-column label="零件编号" align="center" prop="partNo" width="120" />
        <el-table-column label="零件名称" align="center" prop="partName" :show-overflow-tooltip="true" />
        <el-table-column label="变更前内容" align="center" prop="beforeContent" :show-overflow-tooltip="true" />
        <el-table-column label="变更后内容" align="center" prop="afterContent" :show-overflow-tooltip="true" />
        <el-table-column label="预估费用" align="center" prop="estimatedCost" width="100" />
        <el-table-column label="预估工时" align="center" prop="estimatedHours" width="100" />
        <el-table-column label="状态" align="center" prop="status" width="90">
          <template #default="scope">
            <el-tag v-if="scope.row.status === 1" type="info">待执行</el-tag>
            <el-tag v-else-if="scope.row.status === 2" type="warning">执行中</el-tag>
            <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
            <el-tag v-else-if="scope.row.status === 4" type="danger">已取消</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
          <template #default="scope">
            <el-tooltip content="开始执行" placement="top" v-if="scope.row.status === 1">
              <el-button link type="primary" icon="VideoPlay" @click="handleExecuteItem(scope.row, 1)" v-hasPermi="['designChange:apply:execute']"></el-button>
            </el-tooltip>
            <el-tooltip content="完成执行" placement="top" v-if="scope.row.status === 2">
              <el-button link type="primary" icon="CircleCheck" @click="handleExecuteItem(scope.row, 2)" v-hasPermi="['designChange:apply:execute']"></el-button>
            </el-tooltip>
            <el-tooltip content="修改" placement="top" v-if="scope.row.status === 1">
              <el-button link type="primary" icon="Edit" @click="handleUpdateItem(scope.row)" v-hasPermi="['designChange:apply:edit']"></el-button>
            </el-tooltip>
            <el-tooltip content="删除" placement="top" v-if="scope.row.status === 1">
              <el-button link type="primary" icon="Delete" @click="handleDeleteItem(scope.row)" v-hasPermi="['designChange:apply:edit']"></el-button>
            </el-tooltip>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog :title="itemTitle" v-model="itemOpen" width="700px" append-to-body>
      <el-form ref="itemRef" :model="itemForm" :rules="itemRules" label-width="100px">
        <el-row>
          <el-col :span="12">
            <el-form-item label="明细编号" prop="itemNo">
              <el-input v-model="itemForm.itemNo" placeholder="请输入明细编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="变更类型" prop="itemType">
              <el-select v-model="itemForm.itemType" placeholder="请选择变更类型" style="width: 100%">
                <el-option label="零件变更" :value="1" />
                <el-option label="工艺变更" :value="2" />
                <el-option label="材料变更" :value="3" />
                <el-option label="其他" :value="4" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="零件编号" prop="partNo">
              <el-input v-model="itemForm.partNo" placeholder="请输入零件编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件名称" prop="partName">
              <el-input v-model="itemForm.partName" placeholder="请输入零件名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="预估费用" prop="estimatedCost">
              <el-input-number v-model="itemForm.estimatedCost" :precision="2" :step="100" placeholder="请输入预估费用" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预估工时" prop="estimatedHours">
              <el-input-number v-model="itemForm.estimatedHours" :precision="2" :step="1" placeholder="请输入预估工时" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="变更前内容" prop="beforeContent">
          <el-input v-model="itemForm.beforeContent" type="textarea" :rows="3" placeholder="请输入变更前内容" />
        </el-form-item>
        <el-form-item label="变更后内容" prop="afterContent">
          <el-input v-model="itemForm.afterContent" type="textarea" :rows="3" placeholder="请输入变更后内容" />
        </el-form-item>
        <el-form-item label="变更原因" prop="changeReason">
          <el-input v-model="itemForm.changeReason" type="textarea" :rows="2" placeholder="请输入变更原因" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="itemForm.remark" type="textarea" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitItemForm">确 定</el-button>
          <el-button @click="itemOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="DesignChangeApply">
import { listDesignChange, getDesignChange, delDesignChange, addDesignChange, updateDesignChange, reviewDesignChange, confirmDesignChange, submitDesignChange, listDesignChangeItem, addDesignChangeItem, updateDesignChangeItem, delDesignChangeItem, executeDesignChangeItem, analyzeDesignChangeImpact } from "@/api/designChange/apply";
import { listContract } from "@/api/system/contract";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance, onMounted, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { useRoute, useRouter } from 'vue-router';

const route = useRoute();
const router = useRouter();
const { proxy } = getCurrentInstance();

const designChangeList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const contractOptions = ref([]);

const reviewOpen = ref(false);
const confirmOpen = ref(false);
const currentId = ref(undefined);

const reviewForm = ref({
  reviewResult: 1,
  reviewComment: undefined
});

const confirmForm = ref({
  confirmResult: 1,
  confirmComment: undefined
});

const reviewRules = {
  reviewResult: [{ required: true, message: "请选择评审结果", trigger: "change" }],
  reviewComment: [{ required: true, message: "请输入评审意见", trigger: "blur" }]
};

const confirmRules = {
  confirmResult: [{ required: true, message: "请选择确认结果", trigger: "change" }],
  confirmComment: [{ required: true, message: "请输入确认说明", trigger: "blur" }]
};

const detailOpen = ref(false);
const detailTitle = ref("");
const itemLoading = ref(false);
const itemList = ref([]);
const itemOpen = ref(false);
const itemTitle = ref("");
const currentChangeId = ref(undefined);
const impactOpen = ref(false);
const impactResult = ref({
  differenceRecords: [],
  affectedParts: [],
  affectedWorkOrders: [],
  affectedBoms: [],
  affectedPurchaseRequests: [],
  affectedPurchaseOrders: [],
  affectedScheduleDetails: [],
  affectedRepairOrders: [],
  affectedTrialMolds: [],
  affectedDeliveries: [],
  suggestedActions: {},
  summary: {}
});

const itemForm = ref({});

const itemRules = {
  itemNo: [{ required: true, message: "明细编号不能为空", trigger: "blur" }],
  itemType: [{ required: true, message: "变更类型不能为空", trigger: "change" }]
};

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    changeNo: undefined,
    changeName: undefined,
    changeType: undefined,
    status: undefined
  },
  rules: {
    changeName: [{ required: true, message: "设变名称不能为空", trigger: "blur" }],
    changeType: [{ required: true, message: "设变类型不能为空", trigger: "change" }],
    reason: [{ required: true, message: "设变原因不能为空", trigger: "blur" }],
    changeContent: [{ required: true, message: "设变内容不能为空", trigger: "blur" }],
    applyDate: [{ required: true, message: "申请日期不能为空", trigger: "blur" }]
  }
});

const { queryParams, form, rules } = toRefs(data);

function getList() {
  loading.value = true;
  listDesignChange(queryParams.value).then(response => {
    designChangeList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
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
  open.value = true;
  title.value = "新增设变申请";
}

function handleUpdate(row) {
  reset();
  const id = row.id || ids.value;
  getDesignChange(id).then(response => {
    form.value = response;
    if (form.value.applyDate) form.value.applyDate = parseTime(form.value.applyDate, '{y}-{m}-{d}');
    open.value = true;
    title.value = "修改设变申请";
  });
}

function submitForm() {
  proxy.$refs["designChangeRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateDesignChange(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addDesignChange(form.value).then(response => {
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
    changeNo: undefined,
    changeName: undefined,
    moldId: undefined,
    moldNo: undefined,
    moldName: undefined,
    partId: undefined,
    partNo: undefined,
    partName: undefined,
    processId: undefined,
    processName: undefined,
    contractId: undefined,
    contractNo: undefined,
    changeType: undefined,
    changeSource: undefined,
    urgency: 1,
    reason: undefined,
    changeContent: undefined,
    impactAnalysis: undefined,
    estimatedCost: undefined,
    estimatedDays: undefined,
    feeType: undefined,
    status: 1,
    applyDate: parseTime(new Date(), '{y}-{m}-{d}'),
    fileUrl: undefined,
    remark: undefined
  };
  proxy.resetForm("designChangeRef");
}

function cancel() {
  open.value = false;
  reset();
}

function handleDelete(row) {
  const deleteIds = row.id || ids.value;
  ElMessageBox.confirm('是否确认删除设变申请编号为"' + deleteIds + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delDesignChange(deleteIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function contractOptionLabel(item) {
  return [item?.contractNo ?? item?.contract_no, item?.contractName ?? item?.contract_name].filter(Boolean).join(" - ") || `ID:${item?.id}`;
}

function getContractOptions() {
  listContract({ pageSize: 1000 }).then(response => {
    contractOptions.value = response.rows;
  });
}

function handleContractChange(val) {
  const contract = contractOptions.value.find(item => item.id === val);
  if (contract) {
    form.value.contractNo = contract.contractNo;
  }
}

function handleSubmit(row) {
  ElMessageBox.confirm('确认提交该设变申请进行评审？', '提示', {
    type: 'warning'
  }).then(function() {
    return submitDesignChange(row.id);
  }).then(() => {
    getList();
    ElMessage.success("提交成功");
  }).catch(() => {});
}

function handleReview(row) {
  currentId.value = row.id;
  reviewForm.value = {
    reviewResult: 1,
    reviewComment: undefined
  };
  reviewOpen.value = true;
}

function submitReview() {
  proxy.$refs["reviewRef"].validate(valid => {
    if (valid) {
      const data = {
        id: currentId.value,
        reviewResult: reviewForm.value.reviewResult,
        reviewComment: reviewForm.value.reviewComment
      };
      reviewDesignChange(data).then(response => {
        ElMessage.success("评审成功");
        reviewOpen.value = false;
        getList();
      });
    }
  });
}

function handleConfirm(row) {
  currentId.value = row.id;
  confirmForm.value = {
    confirmResult: 1,
    confirmComment: undefined
  };
  confirmOpen.value = true;
}

function submitConfirm() {
  proxy.$refs["confirmRef"].validate(valid => {
    if (valid) {
      const data = {
        id: currentId.value,
        confirmResult: confirmForm.value.confirmResult,
        confirmComment: confirmForm.value.confirmComment
      };
      confirmDesignChange(data).then(response => {
        ElMessage.success("确认成功");
        confirmOpen.value = false;
        getList();
      });
    }
  });
}

function handleDetail(row) {
  currentChangeId.value = row.id;
  detailTitle.value = "设变明细 - " + row.changeNo;
  detailOpen.value = true;
  getItemList();
}

function getItemList() {
  itemLoading.value = true;
  listDesignChangeItem(currentChangeId.value).then(response => {
    itemList.value = response.data || [];
    itemLoading.value = false;
  }).catch(() => {
    itemLoading.value = false;
  });
}

function resetItemForm() {
  itemForm.value = {
    id: undefined,
    changeId: currentChangeId.value,
    itemNo: undefined,
    itemType: undefined,
    partNo: undefined,
    partName: undefined,
    beforeContent: undefined,
    afterContent: undefined,
    changeReason: undefined,
    estimatedCost: undefined,
    estimatedHours: undefined,
    remark: undefined
  };
}

function handleAddItem() {
  resetItemForm();
  itemOpen.value = true;
  itemTitle.value = "新增设变明细";
}

function handleUpdateItem(row) {
  resetItemForm();
  itemForm.value = { ...row };
  itemOpen.value = true;
  itemTitle.value = "修改设变明细";
}

function submitItemForm() {
  proxy.$refs["itemRef"].validate(valid => {
    if (valid) {
      itemForm.value.changeId = currentChangeId.value;
      if (itemForm.value.id != undefined) {
        updateDesignChangeItem(itemForm.value).then(response => {
          ElMessage.success("修改成功");
          itemOpen.value = false;
          getItemList();
        });
      } else {
        addDesignChangeItem(itemForm.value).then(response => {
          ElMessage.success("新增成功");
          itemOpen.value = false;
          getItemList();
        });
      }
    }
  });
}

function handleDeleteItem(row) {
  ElMessageBox.confirm('是否确认删除该设变明细？', '提示', {
    type: 'warning'
  }).then(function() {
    return delDesignChangeItem(row.id);
  }).then(() => {
    getItemList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function handleExecuteItem(row, action) {
  const actionText = action === 1 ? '开始执行' : '完成执行';
  ElMessageBox.confirm(`确认${actionText}该设变明细？`, '提示', {
    type: 'warning'
  }).then(function() {
    return executeDesignChangeItem({
      id: row.id,
      action: action
    });
  }).then(() => {
    getItemList();
    ElMessage.success(`${actionText}成功`);
  }).catch(() => {});
}

function handleAnalyzeImpact() {
  const params = {};
  if (form.value.id) params.changeId = form.value.id;
  if (form.value.moldId) params.moldId = form.value.moldId;
  if (form.value.partId) params.partId = form.value.partId;
  if (form.value.processId) params.processId = form.value.processId;
  if (form.value.contractId) params.contractId = form.value.contractId;
  
  if (Object.keys(params).length === 0) {
    ElMessage.warning('请先选择关联的模具、零件或工艺');
    return;
  }
  
  analyzeDesignChangeImpact(params).then(response => {
    impactResult.value = response.data;
    impactOpen.value = true;
  });
}

getContractOptions();
getList();

async function applyPhase4WorkbenchFocus() {
  const focus = String(route.query.focus || "").trim();
  if (focus !== "design-change" || !route.query.changeNo) {
    return;
  }
  queryParams.value.changeNo = String(route.query.changeNo);
  queryParams.value.pageNum = 1;
  await new Promise((resolve) => {
    listDesignChange(queryParams.value).then(response => {
      designChangeList.value = response.rows;
      total.value = response.total;
      resolve();
    }).catch(() => resolve());
  });
  const nextQuery = { ...route.query };
  delete nextQuery.focus;
  delete nextQuery.changeNo;
  await router.replace({
    path: route.path,
    query: nextQuery
  });
}

async function autoOpenFromMessage() {
  if (route.query.autoOpen !== "1") {
    return;
  }
  const changeId = Number(route.query.changeId);
  if (!changeId) {
    return;
  }
  const detail = await getDesignChange(changeId);
  if (!detail?.id) {
    return;
  }
  if (detail.changeNo) {
    queryParams.value.changeNo = detail.changeNo;
    queryParams.value.pageNum = 1;
    await new Promise((resolve) => {
      listDesignChange(queryParams.value).then(response => {
        designChangeList.value = response.rows;
        total.value = response.total;
        resolve();
      }).catch(() => resolve());
    });
  }
  handleDetail(detail);
  const nextQuery = { ...route.query };
  delete nextQuery.autoOpen;
  delete nextQuery.changeId;
  await router.replace({
    path: route.path,
    query: nextQuery
  });
}

onMounted(async () => {
  if (route.query.focus === "design-change" && route.query.changeNo) {
    await applyPhase4WorkbenchFocus();
    return;
  }
  if (route.query.autoOpen === "1" && route.query.changeId) {
    await autoOpenFromMessage();
    return;
  }
  if (route.query.contractId) {
    handleAddFromContract(route.query);
  } else if (route.query.workOrderId) {
    handleAddFromWorkOrder(route.query);
  } else if (route.query.processId) {
    handleAddFromProcess(route.query);
  } else if (route.query.moldId) {
    handleAddFromMold(route.query);
  } else if (route.query.partId) {
    handleAddFromPart(route.query);
  }
});

watch(
  () => `${route.query.t ?? ""}-${route.query.changeId ?? ""}-${route.query.autoOpen ?? ""}-${route.query.focus ?? ""}-${route.query.changeNo ?? ""}`,
  async () => {
    if (route.query.focus === "design-change" && route.query.changeNo) {
      await applyPhase4WorkbenchFocus();
      return;
    }
    if (route.query.autoOpen === "1" && route.query.changeId) {
      await autoOpenFromMessage();
    }
  }
);

function handleAddFromContract(query) {
  reset();
  form.value.contractId = parseInt(query.contractId);
  form.value.contractNo = query.contractNo;
  form.value.moldId = query.moldId ? parseInt(query.moldId) : undefined;
  form.value.moldNo = query.moldNo;
  form.value.moldName = query.moldName;
  form.value.partId = query.partId ? parseInt(query.partId) : undefined;
  form.value.partNo = query.partNo;
  form.value.partName = query.partName;
  form.value.processId = query.processId ? parseInt(query.processId) : undefined;
  form.value.processName = query.processName;
  form.value.changeName = query.contractName + ' - 设变申请';
  form.value.changeType = 1;
  open.value = true;
  title.value = "新增设变申请";
}

function handleAddFromWorkOrder(query) {
  reset();
  form.value.contractId = query.contractId ? parseInt(query.contractId) : undefined;
  form.value.contractNo = query.contractNo;
  form.value.moldId = query.moldId ? parseInt(query.moldId) : undefined;
  form.value.moldNo = query.moldNo;
  form.value.moldName = query.moldName;
  form.value.partId = query.partId ? parseInt(query.partId) : undefined;
  form.value.partNo = query.partNo;
  form.value.partName = query.partName;
  form.value.processId = query.processId ? parseInt(query.processId) : undefined;
  form.value.processName = query.processName;
  form.value.changeName = query.moldName + ' - ' + query.partName + ' - 设变申请';
  form.value.changeType = parseInt(query.changeType) || 2;
  form.value.changeSource = '加工问题';
  open.value = true;
  title.value = "新增设变申请（来自加工单）";
}

function handleAddFromProcess(query) {
  reset();
  form.value.processId = query.processId ? parseInt(query.processId) : undefined;
  form.value.processName = query.processName;
  form.value.changeName = query.processName + ' - 工艺设变申请';
  form.value.changeType = parseInt(query.changeType) || 3;
  form.value.changeSource = '工艺问题';
  open.value = true;
  title.value = "新增设变申请（来自工艺）";
}

function handleAddFromMold(query) {
  reset();
  form.value.moldId = query.moldId ? parseInt(query.moldId) : undefined;
  form.value.moldNo = query.moldNo;
  form.value.moldName = query.moldName;
  form.value.changeName = query.moldNo + ' - ' + query.moldName + ' - 设变申请';
  form.value.changeType = parseInt(query.changeType) || 2;
  form.value.changeSource = '设计问题';
  open.value = true;
  title.value = "新增设变申请（来自模具）";
}

function handleAddFromPart(query) {
  reset();
  form.value.partId = query.partId ? parseInt(query.partId) : undefined;
  form.value.partNo = query.partNo;
  form.value.partName = query.partName;
  form.value.moldId = query.moldId ? parseInt(query.moldId) : undefined;
  form.value.moldNo = query.moldNo;
  form.value.moldName = query.moldName;
  form.value.changeName = query.partNo + ' - ' + query.partName + ' - 设变申请';
  form.value.changeType = parseInt(query.changeType) || 2;
  form.value.changeSource = '设计问题';
  open.value = true;
  title.value = "新增设变申请（来自零件）";
}
</script>
