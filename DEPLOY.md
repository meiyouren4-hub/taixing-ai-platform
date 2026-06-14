# Taixing AI Platform — 零成本部署指南

全程免费，无需域名，约 30 分钟完成。

---

## 准备工作

注册以下账号（全部免费）：

| 平台 | 用途 | 链接 | 时间 |
|------|------|------|------|
| GitHub | 代码托管 | github.com | 5min |
| Vercel | 前端托管 | vercel.com | 2min |
| Railway | 后端托管 | railway.app | 2min |
| Neon | Postgres 数据库 | neon.tech | 2min |
| Neo4j Aura | 图数据库 | console.neo4j.io | 5min |
| Upstash | Redis 缓存 | upstash.com | 2min |

---

## 第1步：推送代码到 GitHub

```bash
# 在本机执行
cd C:\鸿镇\taixing-ai-platform

git add .
git commit -m "init: Taixing AI Platform v1.0.0"

# 在 GitHub 创建空仓库 taixing-ai-platform（不要勾选任何初始化选项）
git remote add origin https://github.com/你的用户名/taixing-ai-platform.git
git push -u origin main
```

---

## 第2步：创建 PostgreSQL 数据库（Neon）

1. 打开 https://console.neon.tech
2. 创建项目 `taixing-db`
3. 区域选 **Singapore**（亚洲延迟最低）
4. 复制连接串，类似：
   ```
   postgresql://user:pass@ep-xxx.us-east-2.aws.neon.tech/taixing?sslmode=require
   ```
5. 保存到记事本，后面要用

---

## 第3步：创建 Neo4j 图数据库（Aura）

1. 打开 https://console.neo4j.io
2. 创建免费实例 **AuraDB Free**（200k nodes）
3. 区域选 **Asia Pacific / Singapore**
4. 创建完成后复制：
   - URI（类似 `neo4j+s://xxx.databases.neo4j.io`）
   - 用户名（`neo4j`）
   - 密码
5. 保存到记事本

---

## 第4步：创建 Redis（Upstash）

1. 打开 https://console.upstash.com
2. 创建 Redis 数据库 `taixing-cache`
3. 区域选 **Singapore**
4. 复制 REST URL
5. 保存到记事本

---

## 第5步：部署后端到 Railway

```bash
# 安装 Railway CLI（在任意终端执行）
npm install -g @railway/cli

# 登录
railway login

# 克隆你的代码
git clone https://github.com/你的用户名/taixing-ai-platform.git
cd taixing-ai-platform

# 初始化 Railway 项目
railway init

# 设置环境变量（逐个添加）
railway variables set ENVIRONMENT=production
railway variables set LOG_LEVEL=INFO
railway variables set CORS_ORIGINS=https://taixing-ai.vercel.app
railway variables set JWT_SECRET=$(openssl rand -hex 32)
railway variables set LLM_API_KEY=sk-your-key-here
railway variables set LLM_BASE_URL=https://api.openai.com/v1
railway variables set LLM_MODEL=gpt-4o-mini
railway variables set RATE_LIMIT_MAX_REQUESTS=200

# 数据库连接串
railway variables set DATABASE_URL=postgresql://...（粘贴 Neon 的连接串）
railway variables set NEO4J_URI=neo4j+s://...（粘贴 Aura 的 URI）
railway variables set NEO4J_USER=neo4j
railway variables set NEO4J_PASSWORD=...（粘贴 Aura 密码）
railway variables set REDIS_URL=rediss://...（粘贴 Upstash URL）

# 部署
railway up --detach
```

部署完成后会得到一个 URL：
```
https://taixing-backend.up.railway.app
```

验证：
```bash
curl https://taixing-backend.up.railway.app/health
curl https://taixing-backend.up.railway.app/docs
```

---

## 第6步：部署前端到 Vercel

方法 A — 自动连接 GitHub（推荐）：

1. 打开 https://vercel.com/new
2. **Import Git Repository** → 选择 `taixing-ai-platform`
3. 设置：
   - **Root Directory:** `frontend`（点击 Edit 修改）
   - **Framework Preset:** Next.js（自动检测）
   - **Environment Variables:**
     - `NEXT_PUBLIC_API_URL` = `https://taixing-backend.up.railway.app`
4. 点击 **Deploy**
5. 等待 2 分钟

部署完成后：
```
https://taixing-ai.vercel.app
```

---

## 第7步：验证上线状态

```bash
# 1. 后端 API 文档
open https://taixing-backend.up.railway.app/docs

# 2. 前端页面
open https://taixing-ai.vercel.app

# 3. 健康检查
curl https://taixing-backend.up.railway.app/health
```

---

## 第8步：功能验证

### 测试1：角色查询
```bash
curl https://taixing-backend.up.railway.app/graph/characters
```

### 测试2：GraphRAG 问答
```bash
curl -X POST https://taixing-backend.up.railway.app/graph/query/v2 \
  -H "Content-Type: application/json" \
  -d '{"query": "陆隐为什么进入星空战院"}'
```

### 测试3：角色聊天
```bash
curl -X POST https://taixing-backend.up.railway.app/chat/character \
  -H "Content-Type: application/json" \
  -d '{"character_name": "陆隐", "message": "你是谁？"}'
```

### 测试4：世界推进
```bash
curl -X POST https://taixing-backend.up.railway.app/world/tick
curl https://taixing-backend.up.railway.app/world/state
```

---

## 第9步：后续优化（非必须）

| 优化项 | 成本 | 说明 |
|--------|------|------|
| 绑定自定义域名 | $10-15/年 | taixing-ai.com |
| Railway 升级付费 | $5-20/月 | 更多副本和内存 |
| Vercel Pro | $20/月 | 团队协作功能 |
| Neo4j Aura Professional | $65/月 | 更大容量 |
| 添加 API 密钥验证 | 免费 | 防止被刷 |

---

## 第10步：日常维护

```bash
# 更新代码后重新部署
git add .
git commit -m "update: xxx"
git push

# Railway 会自动重新部署
# Vercel 会自动重新部署

# 手动迁移数据库
railway run alembic upgrade head
```

---

**全程免费：** Vercel（Free）+ Railway（$5 额度）+ Neon（Free）+ Neo4j Aura（Free）+ Upstash（Free）+ GitHub（Free）

**不需要买域名，不需要买服务器，不需要 Docker。**