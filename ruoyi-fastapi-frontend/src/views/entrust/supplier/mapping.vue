<template>
   <div class="app-container">
      <el-row :gutter="10" class="mb8">
         <el-col :span="1.5">
            <el-button type="primary" plain icon="Plus" @click="handleAdd">新增</el-button>
         </el-col>
         <el-col :span="1.5">
            <el-button type="warning" plain icon="Refresh" @click="handleSyncAll" :loading="syncLoading">
               同步所有供应商能力
            </el-button>
         </el-col>
      </el-row>

      <el-table v-loading="loading" :data="mappingList" border>
         <el-table-column label="分类名称" prop="category_name" min-width="160" />
         <el-table-column label="对应工序" min-width="400">
            <template #default="scope">
               <template v-if="scope.row.process_code_ids && scope.row.process_code_ids.length > 0">
                  <el-tag v-for="pid in scope.row.process_code_ids" :key="pid" size="small" class="cap-tag">
                     {{ processNameMap[pid] || pid }}
                  </el-tag>
               </template>
               <span v-else style="color: #999">无</span>
            </template>
         </el-table-column>
         <el-table-column label="状态" align="center" width="80">
            <template #default="scope">
               <el-tag v-if="scope.row.is_active === 1" type="success" size="small">启用</el-tag>
               <el-tag v-else type="info" size="small">停用</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="备注" prop="remark" min-width="160" show-overflow-tooltip />
         <el-table-column label="操作" align="center" width="150" fixed="right">
            <template #default="scope">
               <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)">修改</el-button>
               <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)">删除</el-button>
            </template>
         </el-table-column>
      </el-table>

      <!-- 新增/修改对话框 -->
      <el-dialog :title="dialogTitle" v-model="dialogOpen" width="600px" append-to-body>
         <el-form ref="mappingRef" :model="mappingForm" :rules="mappingRules" label-width="100px">
            <el-form-item label="分类名称" prop="category_name">
               <el-input v-model="mappingForm.category_name" placeholder="如 快丝、慢丝、沙迪克慢丝（较贵）" />
            </el-form-item>
            <el-form-item label="对应工序" prop="process_code_ids">
               <el-select v-model="mappingForm.process_code_ids" multiple placeholder="选择该分类对应的工序" style="width: 100%">
                  <el-option v-for="item in processCodeOptions" :key="item.id" :label="item.name + ' (' + item.code + ')'" :value="item.id" />
               </el-select>
            </el-form-item>
            <el-form-item label="备注" prop="remark">
               <el-input v-model="mappingForm.remark" type="textarea" placeholder="备注（选填）" />
            </el-form-item>
         </el-form>
         <template #footer>
            <el-button @click="dialogOpen = false">取 消</el-button>
            <el-button type="primary" @click="submitForm">确 定</el-button>
         </template>
      </el-dialog>
   </div>
</template>

<script setup name="CategoryMapping">
import { ref, onMounted } from 'vue'
import { listCategoryMapping, addCategoryMapping, updateCategoryMapping, delCategoryMapping, syncAllCapabilities } from '@/api/entrust/supplier'
import { listProcessCodes } from '@/api/entrust/process'

const { proxy } = getCurrentInstance()

const loading = ref(false)
const syncLoading = ref(false)
const mappingList = ref([])
const processCodeOptions = ref([])
const processNameMap = ref({})

// 对话框
const dialogOpen = ref(false)
const dialogTitle = ref('')
const mappingForm = ref({
   id: undefined,
   category_name: '',
   process_code_ids: [],
   remark: '',
})
const mappingRules = {
   category_name: [{ required: true, message: '分类名称不能为空', trigger: 'blur' }],
}

/** 获取工序代码列表 */
function loadProcessCodes() {
   listProcessCodes().then(res => {
      processCodeOptions.value = res.data || []
      const map = {}
      for (const item of res.data || []) {
         map[item.id] = item.name
      }
      processNameMap.value = map
   })
}

/** 获取映射列表 */
function getList() {
   loading.value = true
   listCategoryMapping().then(res => {
      mappingList.value = res.data || []
      loading.value = false
   }).catch(() => {
      loading.value = false
   })
}

function resetForm() {
   mappingForm.value = {
      id: undefined,
      category_name: '',
      process_code_ids: [],
      remark: '',
   }
   proxy.resetForm('mappingRef')
}

function handleAdd() {
   resetForm()
   dialogTitle.value = '新增分类映射'
   dialogOpen.value = true
}

function handleUpdate(row) {
   resetForm()
   mappingForm.value = {
      id: row.id,
      category_name: row.category_name,
      process_code_ids: [...(row.process_code_ids || [])],
      remark: row.remark || '',
   }
   dialogTitle.value = '修改分类映射'
   dialogOpen.value = true
}

function submitForm() {
   proxy.$refs['mappingRef'].validate(valid => {
      if (valid) {
         const data = {
            category_name: mappingForm.value.category_name,
            process_code_ids: mappingForm.value.process_code_ids,
            remark: mappingForm.value.remark || null,
         }
         if (mappingForm.value.id) {
            updateCategoryMapping(mappingForm.value.id, data).then(() => {
               proxy.$modal.msgSuccess('修改成功')
               dialogOpen.value = false
               getList()
            })
         } else {
            addCategoryMapping(data).then(() => {
               proxy.$modal.msgSuccess('新增成功')
               dialogOpen.value = false
               getList()
            })
         }
      }
   })
}

function handleDelete(row) {
   proxy.$modal.confirm(`是否确认删除分类映射「${row.category_name}」？`).then(() => {
      return delCategoryMapping(row.id)
   }).then(() => {
      getList()
      proxy.$modal.msgSuccess('删除成功')
   }).catch(() => {})
}

function handleSyncAll() {
   proxy.$modal.confirm('确认根据当前映射规则，重新同步所有供应商的能力数据？').then(() => {
      syncLoading.value = true
      syncAllCapabilities().then(res => {
         proxy.$modal.msgSuccess(res.msg || '同步完成')
         syncLoading.value = false
      }).catch(() => {
         syncLoading.value = false
      })
   }).catch(() => {})
}

onMounted(() => {
   loadProcessCodes()
   getList()
})
</script>

<style scoped>
.cap-tag {
   margin: 2px 4px 2px 0;
}
</style>
