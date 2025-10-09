---
id: BP-archive-editor
group_id: knowledge-smith
type: Blueprint
feature: archive-editor
requirement: REQ-archive-editor
---

<!-- info-section -->
> status: In Progress
> update_date: 2025-10-09
> summary_context: 透過 git tag 封存 editor 實作，清理相關代碼，保留完整恢復能力

<!-- id: sec-root -->
# 專案藍圖 (Blueprint): 封存 RBT Document Editor MCP

<!-- id: sec-data-structures -->
### 1. 核心資料結構 (Core Data Structures)

<!-- id: blk-data-struct-desc, type: paragraph -->
本功能主要涉及檔案系統操作和 git 版本控制，不需要定義新的資料結構

<!-- id: blk-data-struct-list, type: list -->
**資料結構定義**
  - 無新增資料結構

<!-- id: sec-components -->
### 2. 組件規格 (Component Specifications)

<!-- id: blk-components-desc, type: paragraph -->
本藍圖包含三個主要操作組件：Git 標記、代碼清理、文件更新

<!-- id: blk-component-spec-table, type: table -->
| 組件名稱 | 簡介 | 輸入 | 輸出 | 實作 Tasks | 技術驗收標準 |
|---------|------|------|------|-----------|-------------|
| Git Tag 建立與驗證 | 建立包含完整 editor 實作的版本標記並驗證可恢復 | 當前 git 狀態 | tag `v-with-editor` | TASK-001 | tag 存在且可 checkout 恢復完整代碼 |
| Editor 代碼清理 | 刪除 rbt_mcp_server 中所有 editor 相關模組和測試 | 檔案清單 | 清理後的 repo | TASK-002 | editor 相關檔案已刪除，保留功能完整 |
| 文件更新與功能驗證 | 更新 README.md 說明封存情況並驗證保留功能正常 | 封存資訊 | 更新後的 README | TASK-003 | README 包含封存說明，add_document 和 graphiti 功能正常 |

<!-- id: sec-processing-logic -->
### 3. 核心處理邏輯 (Core Processing Logic)

<!-- id: blk-processing-desc, type: paragraph -->
封存流程按照順序執行，確保在清理代碼前已建立完整備份

<!-- id: blk-processing-steps, type: list -->
**處理流程**
  - **步驟 1**: 建立 git tag `v-with-editor` 標記當前版本（包含完整 editor 實作）
  - **步驟 2**: 識別並刪除 editor 相關檔案：
    - `rbt_mcp_server/document_parser.py`
    - `rbt_mcp_server/path_resolver.py`
    - `rbt_mcp_server/tools/` 中所有 editor 工具
    - `tests/tools/` 中所有 editor 測試
    - `tests/test_server.py` 中 editor 相關測試
  - **步驟 3**: **保留**以下重點功能（不刪除）：
    - `rbt_mcp_server/chunking/` - add_document 功能
    - `rbt_mcp_server/graphiti_tools.py` - RAG 功能
  - **步驟 4**: 更新 `rbt_mcp_server/server.py` 移除 editor 工具註冊
  - **步驟 5**: 更新 README.md 加入封存說明區塊
  - **步驟 6**: 驗證 MCP server 能正常啟動，add_document 和 graphiti 功能正常

<!-- id: sec-risks-decisions -->
### 4. 風險、待辦事項與決策 (Risks, Open Questions & Decisions)

<!-- id: blk-adr-table, type: table -->
**設計決策記錄 (ADR)**
| 決策點 | 變更原因 | 最終實作選擇 | 記錄日期 |
|--------|----------|----------|----------|
| 封存方式 | 需要可恢復且不佔用空間 | Git tag + 刪除代碼 | 2025-10-09 |
| Tag 命名 | 需要清楚表達用途 | `v-with-editor` | 2025-10-09 |

<!-- id: blk-risks-list, type: list -->
**風險與待辦**
  - **風險**: 刪除代碼後可能影響其他模組依賴
  - **緩解**: 先檢查 import 依賴，確保只有 server.py 引用 editor
  - **風險**: Git tag 可能被誤刪
  - **緩解**: 在 README 中明確記錄 tag 名稱和用途

<!-- id: sec-task-tracking -->
### 5. Task 拆解與追蹤 (Task Breakdown & Tracking)

<!-- id: blk-task-tracking-table, type: table -->
**實作進度追蹤**
| 組件名稱 | 對應 Tasks | 實作狀態 | 完成度 | 備註 |
|----------|------------|--------|--------|------|
| Git Tag 建立與驗證 | TASK-001 | Pending | 0% | 必須先完成，確保可恢復 |
| Editor 代碼清理 | TASK-002 | Pending | 0% | 依賴 TASK-001 |
| 文件更新與功能驗證 | TASK-003 | Pending | 0% | 依賴 TASK-002 |

<!-- id: blk-effort-estimate, type: list -->
**工時估算**
  - **預估總工時**: 1 小時

<!-- id: sec-validation -->
### 6. 實作後驗證與總結 (Post-Implementation Validation)

<!-- id: blk-lessons-learned, type: list -->
**知識沉澱與教訓 (Lessons Learned)**
  - **設計負債與技術債務**: [待實作後填寫]
  - **低估與過度設計**: [待實作後填寫]
  - **可復用模式/組件**: Git tag 封存模式可用於未來類似情境
