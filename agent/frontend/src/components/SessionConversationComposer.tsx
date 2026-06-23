"use client";

import {
  type ChangeEvent,
  type FormEvent,
  type KeyboardEvent,
  type Ref,
} from "react";
import { ArrowUp, Loader2, Paperclip, X } from "lucide-react";

import { ComposerToolbar } from "@/components/ComposerToolbar";
import {
  DESIGN_UPLOAD_BUSINESS_TYPES,
  DESIGN_UPLOAD_SHEET_TYPES,
  designUploadAccept,
  designUploadActionLabel,
} from "@/components/sessionConversationModel";
import type { AttachmentRef, DesignUploadBusinessType, DesignUploadSheetType } from "@/lib/api";
import type { LocalSettings } from "@/lib/localSettings";
import { t } from "@/lib/localization";
import type { NormalizedRoleCapabilities } from "@/lib/roleProfiles";
import {
  PRODUCTION_UPLOAD_TYPES,
  productionUploadAccept,
  productionUploadActionLabel,
  type ProductionUploadType,
} from "@/modules/production/upload/productionUploadTypes";

export function SessionConversationComposer({
  busy,
  designBusinessType,
  designSheetType,
  designUploadEnabled,
  draft,
  fileInputRef,
  moldZipImportRunning,
  moldZipUploadEnabled,
  outsourceConversationEnabled,
  pendingAttachments,
  productionUploadType,
  roleCapabilities,
  roleKey,
  roleLabel,
  settings,
  uploadingFile,
  onAttachClick,
  onDesignBusinessTypeChange,
  onDesignSheetTypeChange,
  onDraftChange,
  onFileChange,
  onKeyDown,
  onProductionUploadTypeChange,
  onToolbarPrompt,
  onRemoveAttachment,
  onSubmit,
}: {
  busy: boolean;
  designBusinessType: DesignUploadBusinessType;
  designSheetType: DesignUploadSheetType;
  designUploadEnabled: boolean;
  draft: string;
  fileInputRef: Ref<HTMLInputElement>;
  moldZipImportRunning: boolean;
  moldZipUploadEnabled: boolean;
  outsourceConversationEnabled: boolean;
  pendingAttachments: AttachmentRef[];
  productionUploadType: ProductionUploadType;
  roleCapabilities: NormalizedRoleCapabilities;
  roleKey: string;
  roleLabel: string | null;
  settings: LocalSettings;
  uploadingFile: boolean;
  onAttachClick: () => void;
  onDesignBusinessTypeChange: (value: DesignUploadBusinessType) => void;
  onDesignSheetTypeChange: (value: DesignUploadSheetType) => void;
  onDraftChange: (value: string) => void;
  onFileChange: (event: ChangeEvent<HTMLInputElement>) => void;
  onKeyDown: (event: KeyboardEvent<HTMLTextAreaElement>) => void;
  onProductionUploadTypeChange: (value: ProductionUploadType) => void;
  onToolbarPrompt?: (prompt: string) => void;
  onRemoveAttachment: (index: number) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}) {
  const sendDisabled = busy || uploadingFile || !draft.trim();
  return (
    <form className="chat-input-bar" onSubmit={onSubmit}>
      <ComposerToolbar
        capabilities={roleCapabilities}
        roleKey={roleKey}
        roleLabel={roleLabel}
        surface="session"
        onPreparedMessage={onToolbarPrompt}
      />
      {pendingAttachments.length > 0 ? (
        <div className="composer-attachments">
          {pendingAttachments.map((attachment, index) => (
            <div
              className="composer-attachment-chip"
              key={`${attachment.file_id ?? attachment.relative_path ?? index}:${index}`}
            >
              <span>{attachment.original_filename ?? attachment.relative_path}</span>
              <button
                aria-label={settings.language === "en-US" ? "Remove file" : "移除文件"}
                type="button"
                onClick={() => onRemoveAttachment(index)}
              >
                <X size={14} />
              </button>
            </div>
          ))}
        </div>
      ) : null}
      <textarea
        aria-label="输入消息"
        placeholder={
          designUploadEnabled
            ? t(settings, "可上传五金/钢料料单，也可以输入设计侧补充说明...")
            : moldZipUploadEnabled
              ? t(settings, "可上传模具 ZIP 或核算清单，导入/预览结果会在会话卡片里显示，也可以输入排产侧问题...")
              : outsourceConversationEnabled
                ? t(settings, "输入消息，查询委外项目、工单进度或加工商协同状态...")
                : t(settings, "输入消息，查询采购订单、明细或供应商协同状态...")
        }
        rows={2}
        value={draft}
        onKeyDown={onKeyDown}
        onChange={(event) => onDraftChange(event.target.value)}
      />
      <div className="chat-input-footer">
        <div className="chat-input-tools">
          {designUploadEnabled ? (
            <>
              <div className="design-sheet-type-toggle" role="radiogroup" aria-label="设计上传类型">
                {DESIGN_UPLOAD_SHEET_TYPES.map((option) => (
                  <button
                    aria-checked={designSheetType === option.value}
                    className="design-sheet-type-button"
                    data-active={designSheetType === option.value}
                    disabled={busy || uploadingFile}
                    key={option.value}
                    role="radio"
                    type="button"
                    onClick={() => onDesignSheetTypeChange(option.value)}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
              <div className="design-sheet-type-toggle" role="radiogroup" aria-label="设计业务类型">
                {DESIGN_UPLOAD_BUSINESS_TYPES.map((option) => (
                  <button
                    aria-checked={designBusinessType === option.value}
                    className="design-sheet-type-button"
                    data-active={designBusinessType === option.value}
                    disabled={busy || uploadingFile}
                    key={option.value}
                    role="radio"
                    type="button"
                    onClick={() => onDesignBusinessTypeChange(option.value)}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
              <input
                ref={fileInputRef}
                hidden
                type="file"
                accept={designUploadAccept(designSheetType)}
                onChange={onFileChange}
              />
              <button
                className="chat-icon-button"
                disabled={busy || uploadingFile}
                type="button"
                aria-label={t(settings, designUploadActionLabel(designSheetType))}
                title={t(settings, designUploadActionLabel(designSheetType))}
                onClick={onAttachClick}
              >
                {uploadingFile ? <Loader2 className="spin" size={18} /> : <Paperclip size={18} />}
              </button>
            </>
          ) : moldZipUploadEnabled ? (
            <>
              <div className="design-sheet-type-toggle" role="radiogroup" aria-label="排产上传类型">
                {PRODUCTION_UPLOAD_TYPES.map((option) => (
                  <button
                    aria-checked={productionUploadType === option.value}
                    className="design-sheet-type-button"
                    data-active={productionUploadType === option.value}
                    disabled={busy || uploadingFile || (option.value === "mold_zip" && moldZipImportRunning)}
                    key={option.value}
                    role="radio"
                    type="button"
                    onClick={() => onProductionUploadTypeChange(option.value)}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
              <input
                ref={fileInputRef}
                hidden
                type="file"
                accept={productionUploadAccept(productionUploadType)}
                onChange={onFileChange}
              />
              <button
                className="chat-icon-button"
                disabled={busy || uploadingFile || (productionUploadType === "mold_zip" && moldZipImportRunning)}
                type="button"
                aria-label={t(settings, productionUploadActionLabel(productionUploadType))}
                title={t(settings, productionUploadActionLabel(productionUploadType))}
                onClick={onAttachClick}
              >
                {uploadingFile || (productionUploadType === "mold_zip" && moldZipImportRunning) ? (
                  <Loader2 className="spin" size={18} />
                ) : (
                  <Paperclip size={18} />
                )}
              </button>
            </>
          ) : null}
        </div>
        <button
          className="chat-send-button"
          disabled={sendDisabled}
          type="submit"
          aria-label={t(settings, "发送")}
        >
          {busy ? <Loader2 className="spin" size={18} /> : <ArrowUp size={18} />}
        </button>
      </div>
    </form>
  );
}
