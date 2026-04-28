import test from "node:test";
import assert from "node:assert/strict";

import {
  getImportProgressPercent,
  getImportProgressPollInterval,
  getImportProgressStageLabel,
} from "../src/views/system/mold/importProgress.js";

test("shows pending-to-first-part stages before any part is processed", () => {
  const baseTask = {
    status: "part_enriching",
    totalJsonFiles: 66,
    skeletonCreatedCount: 66,
    processedPartCount: 0,
  };

  assert.equal(getImportProgressStageLabel("pending"), "绛夊緟鍚庡彴浠诲姟鍚姩");
  assert.equal(getImportProgressStageLabel("preparing_workspace"), "鍑嗗瀵煎叆宸ヤ綔鍖?");
  assert.equal(getImportProgressStageLabel("awaiting_first_part"), "绛夊緟杩涘叆绗竴鏉￠浂浠惰ˉ榻?");

  assert.equal(getImportProgressPercent({ ...baseTask, currentStage: "pending" }), 1);
  assert.equal(getImportProgressPercent({ ...baseTask, currentStage: "preparing_workspace" }), 3);
  assert.equal(getImportProgressPercent({ ...baseTask, currentStage: "resolving_json_root" }), 5);
  assert.equal(getImportProgressPercent({ ...baseTask, currentStage: "collecting_json_files" }), 7);
  assert.equal(getImportProgressPercent({ ...baseTask, currentStage: "building_sheet_index" }), 8);
  assert.equal(getImportProgressPercent({ ...baseTask, currentStage: "building_nc_index" }), 9);
  assert.equal(getImportProgressPercent({ ...baseTask, currentStage: "awaiting_first_part" }), 10);
});

test("keeps part enrichment progress proportional to total parts", () => {
  assert.equal(
    getImportProgressPercent({
      status: "part_enriching",
      currentStage: "part_enriching",
      totalJsonFiles: 66,
      skeletonCreatedCount: 66,
      processedPartCount: 0,
    }),
    10,
  );

  assert.equal(
    getImportProgressPercent({
      status: "part_enriching",
      currentStage: "part_enriching",
      totalJsonFiles: 66,
      skeletonCreatedCount: 66,
      processedPartCount: 1,
    }),
    11.3,
  );

  assert.equal(
    getImportProgressPercent({
      status: "requirement_syncing",
      currentStage: "requirement_syncing",
      totalJsonFiles: 66,
      skeletonCreatedCount: 66,
      processedPartCount: 66,
    }),
    99,
  );
});

test("uses the same proportional rule for larger molds", () => {
  assert.equal(
    getImportProgressPercent({
      status: "part_enriching",
      currentStage: "part_enriching",
      totalJsonFiles: 120,
      skeletonCreatedCount: 120,
      processedPartCount: 1,
    }),
    10.7,
  );

  assert.equal(
    getImportProgressPercent({
      status: "part_enriching",
      currentStage: "part_enriching",
      totalJsonFiles: 120,
      skeletonCreatedCount: 120,
      processedPartCount: 60,
    }),
    52.5,
  );
});

test("uses adaptive polling intervals by stage", () => {
  assert.equal(getImportProgressPollInterval({ currentStage: "pending", status: "part_enriching" }), 1000);
  assert.equal(getImportProgressPollInterval({ currentStage: "building_nc_index", status: "part_enriching" }), 1000);
  assert.equal(getImportProgressPollInterval({ currentStage: "part_enriching", status: "part_enriching" }), 500);
  assert.equal(getImportProgressPollInterval({ currentStage: "requirement_syncing", status: "requirement_syncing" }), 1000);
  assert.equal(getImportProgressPollInterval({ currentStage: "completed", status: "completed" }), 0);
});
