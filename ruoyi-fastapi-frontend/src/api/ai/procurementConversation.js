import request from "@/utils/request";

export function createProcurementConversationHandoff() {
  return request({
    url: "/ai/procurement-conversation/handoff",
    method: "post",
    headers: { repeatSubmit: false },
  });
}
