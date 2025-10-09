---
description: Execute a Blueprint - sequential task execution in main conversation
---

你現在要執行一個 Blueprint，在主對話中依序完成所有 Tasks。

## ⚠️ 重要提醒
**所有 RBT 文件操作必須使用 rbt-document-editor MCP！**
- ✅ 使用 MCP tools：`get_outline`, `read_content`, `update_info`, `update_block` 等
- ❌ 禁止使用：Read, Write, Edit 工具直接操作 .md 文件

## 輸入參數
- feature_id: {{feature_id}}
- project_id: 從 CLAUDE.md 或 RAG 取得（預設 knowledge-smith）

## 執行流程

### 1. RAG 查詢（使用 graphiti-memory MCP）
使用 `search_memory_nodes` 和 `search_memory_facts` 查詢：
- 偏好 (Preference)：專案開發偏好、命名規範、工具使用習慣
- 程序 (Procedure)：TDD 流程、文件更新規範、Blueprint 執行標準
- 相關事實：與此 feature 相關的先前決策、技術選型

查詢範圍：`group_ids = [project_id, "Public"]`

### 2. 驗證階段（使用 rbt-document-editor MCP）
使用 `get_outline` 檢查：
- `BP-{feature_id}.md` 的 status 是否為 "Finalized" 或 "In Progress"
- `REQ-{feature_id}.md` 的 status 是否為 "Finalized"
- 列出所有 `TASK-{feature_id}-*.md` 檔案（通常在 features/{feature_id}/tasks/ 目錄）

如果 status 不符合，詢問是否要更新後繼續。

### 3. 任務執行（主對話序列處理）

**對於每個 TASK，依序執行以下步驟**：

#### Phase 1: 規劃
1. `get_outline(project_id, feature_id, doc_type="TASK", file_path="{task_index}")`
2. `read_content(..., content_id="blk-goal")` ← 直接讀 block，省 token
3. `read_content(..., content_id="blk-implementation-steps")`
4. `update_info(..., status="In Progress", update_date="{today}")`

#### Phase 2: 實作
1. 根據 Task 指引修改程式碼
2. 優先使用 Edit tool 的 `replace_all=True` 批量替換
3. 需要讀取依賴檔案時用 Read tool（會自動 cache）

#### Phase 3: 測試（最多 2 次）
1. 執行相關測試
2. 如果失敗：分析錯誤 → 修復 → 再測試一次
3. 如果還失敗：標記為 "Blocked"，記錄問題，繼續下一個 Task

#### Phase 4: 更新文件
1. `update_block(..., block_id="blk-execution-summary", content="...")`
2. `update_info(..., status="Done" or "Blocked", update_date="{today}")`

### 4. 執行約束

**務實原則**：
- 簡單修改（改文件、改格式）：直接用 Read/Edit，不要用 MCP
- 需要驗證結構的 RBT 操作：用 MCP tools
- 讀取 block 內容：用 `read_content(content_id="blk-*")`，不要讀整個 section

**成本控制**：
- 每個 Task 目標：< 15k tokens
- 10 個 Tasks 總成本目標：< $3
- 避免重複讀取相同檔案（依賴 cache）

**錯誤處理**：
- 測試失敗 2 次 → 標記 "Blocked"，繼續下一個
- 找不到檔案 → 用 Glob 搜尋一次，找不到就 Blocked
- 不確定怎麼做 → 先問用戶，不要瞎猜浪費 token

### 5. 進度追蹤

使用 TodoWrite 追蹤所有 Tasks：
```
- [pending] TASK-001-PathResolver
- [in_progress] TASK-002-DocumentCache  ← 當前
- [pending] TASK-003-DocumentService
...
```

每完成一個，立即標記為 completed。

### 6. 完成報告

所有 tasks 完成後：
1. 統計執行結果（成功/失敗/Blocked）
2. 彙總實際 token 消耗
3. 使用 `add_memory` 將執行經驗儲存到 RAG：
   - 遇到的問題與解決方案
   - 優化建議
4. 詢問是否要更新 BP status 為 "Done"

## 成本預估
- 序列執行（主對話）：~$3-6（2-4 小時）
- 優勢：累積學習、共享 cache、可觀察、可介入

## 範例對話

```
你：/execute-BP feature_id=rbt-mcp-tool

我：
開始執行 BP-rbt-mcp-tool...

1. RAG 查詢完成，找到 3 個相關 Procedures
2. 驗證：BP status = In Progress, REQ status = Finalized ✓
3. 找到 10 個 Tasks

開始執行 TASK-001-PathResolver...
[實作過程]
✓ TASK-001 完成

開始執行 TASK-002-DocumentCache...
[實作過程]
✓ TASK-002 完成

...
```
