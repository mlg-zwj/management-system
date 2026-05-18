import request from "@/utils/request";

export function listSkill(query) {
  return request({
    url: "/ai/skill/list",
    method: "get",
    params: query,
  });
}

export function listSkillAll() {
  return request({
    url: "/ai/skill/all",
    method: "get",
  });
}

export function getSkill(skillId) {
  return request({
    url: "/ai/skill/" + skillId,
    method: "get",
  });
}

export function addSkill(data) {
  return request({
    url: "/ai/skill",
    method: "post",
    data: data,
  });
}

export function updateSkill(data) {
  return request({
    url: "/ai/skill",
    method: "put",
    data: data,
  });
}

export function delSkill(skillId) {
  return request({
    url: "/ai/skill/" + skillId,
    method: "delete",
  });
}

export function listSkillTools(skillCode) {
  return request({
    url: "/ai/skill/" + skillCode + "/tools",
    method: "get",
  });
}

export function updateSkillToolStatus(skillCode, toolCode, status) {
  return request({
    url: "/ai/skill/" + skillCode + "/tools/" + toolCode + "/status",
    method: "put",
    data: { status },
  });
}
