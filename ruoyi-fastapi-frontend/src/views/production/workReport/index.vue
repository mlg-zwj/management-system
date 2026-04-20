<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="工单号" prop="orderNo">
        <el-input
          v-model="queryParams.orderNo"
          placeholder="请输入工单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="执行类型" prop="reportType">
        <el-select v-model="queryParams.reportType" placeholder="请选择" clearable style="width: 150px">
          <el-option label="开工" :value="1" />
          <el-option label="完工" :value="3" />
          <el-option label="暂停" :value="4" />
          <el-option label="质检" :value="5" />
          <el-option label="报工(旧)" :value="2" />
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
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['production:workReport:remove']"
        >
          删除
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="workReportList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="工单号" align="center" prop="orderNo" width="150" />
      <el-table-column label="报工人" align="center" prop="workerName" width="100" />
      <el-table-column label="执行类型" align="center" prop="reportType" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.reportType === 1" type="success">开工</el-tag>
          <el-tag v-else-if="scope.row.reportType === 2" type="primary">报工(旧)</el-tag>
          <el-tag v-else-if="scope.row.reportType === 3" type="info">完工</el-tag>
          <el-tag v-else-if="scope.row.reportType === 4" type="warning">暂停</el-tag>
          <el-tag v-else type="success">质检</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="本次数量" align="center" prop="reportQuantity" width="100" />
      <el-table-column label="合格数量" align="center" prop="qualifiedQuantity" width="100" />
      <el-table-column label="不合格数量" align="center" prop="unqualifiedQuantity" width="100" />
      <el-table-column label="工时(小时)" align="center" prop="workHours" width="100" />
      <el-table-column label="使用设备" align="center" prop="equipmentName" width="150" />
      <el-table-column label="开始时间" align="center" prop="startTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.startTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="结束时间" align="center" prop="endTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.endTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="记录时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="备注" align="center" prop="remark" :show-overflow-tooltip="true" />
      <el-table-column label="操作" align="center" width="100" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="删除" placement="top">
            <el-button
              link
              type="primary"
              icon="Delete"
              @click="handleDelete(scope.row)"
              v-hasPermi="['production:workReport:remove']"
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
  </div>
</template>

<script setup name="WorkReport">
import { listWorkReport, delWorkReport } from '@/api/production/workReport'
import { parseTime } from '@/utils/ruoyi'
import { ref, reactive, toRefs, getCurrentInstance } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const { proxy } = getCurrentInstance()

const workReportList = ref([])
const loading = ref(true)
const showSearch = ref(true)
const ids = ref([])
const multiple = ref(true)
const total = ref(0)

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    orderNo: undefined,
    reportType: undefined
  }
})

const { queryParams } = toRefs(data)

function getList() {
  loading.value = true
  listWorkReport(queryParams.value)
    .then((response) => {
      workReportList.value = response.rows
      total.value = response.total
      loading.value = false
    })
    .catch(() => {
      loading.value = false
    })
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  proxy.resetForm('queryRef')
  handleQuery()
}

function handleSelectionChange(selection) {
  ids.value = selection.map((item) => item.id)
  multiple.value = !selection.length
}

function handleDelete(row) {
  const workReportIds = row.id || ids.value
  ElMessageBox.confirm('是否确认删除报工记录编号为"' + workReportIds + '"的数据项？', '提示', {
    type: 'warning'
  })
    .then(function () {
      return delWorkReport(workReportIds)
    })
    .then(() => {
      getList()
      ElMessage.success('删除成功')
    })
    .catch(() => {})
}

getList()
</script>
