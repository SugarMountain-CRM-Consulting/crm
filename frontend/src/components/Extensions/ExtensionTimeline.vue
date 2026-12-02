<!-- OLIB-FORK FILE: not part of upstream Frappe CRM. Timeline on the record page of a module. -->
<template>
  <div class="flex h-full min-h-0 flex-col">
    <TimelineContainer>
      <ActivityTimeline :activities="timeline.data || []" :loading="timeline.loading" />
    </TimelineContainer>
    <div class="flex shrink-0 flex-col gap-2 border-t px-3 py-3 sm:px-10">
      <Textarea v-model="comment" :placeholder="__('Add a comment…')" :rows="2" />
      <div class="flex justify-end">
        <Button
          variant="solid"
          :label="__('Comment')"
          :disabled="!comment.trim()"
          :loading="posting"
          @click="postComment"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
// Activity of a record of a DocType added by another app (hook crm_extensions).
import { sessionStore } from '@/stores/session'
import { Button, Textarea, call, createResource } from 'frappe-ui'
import {
  ActivityTimeline,
  TimelineContainer,
} from '@framework/ui/components/ActivityTimeline'
import { ref } from 'vue'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})

const { user } = sessionStore()
const comment = ref('')
const posting = ref(false)

const timeline = createResource({
  url: 'crm.api.extensions.get_timeline',
  params: { doctype: props.doctype, name: props.docname },
  auto: true,
})

async function postComment() {
  posting.value = true
  try {
    await call('frappe.desk.form.utils.add_comment', {
      reference_doctype: props.doctype,
      reference_name: props.docname,
      content: comment.value.trim().replace(/\n/g, '<br>'),
      comment_email: user,
      comment_by: user,
    })
    comment.value = ''
    timeline.reload()
  } finally {
    posting.value = false
  }
}

defineExpose({ reload: () => timeline.reload() })
</script>
