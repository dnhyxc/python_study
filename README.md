from main import get_databasefrom sqlalchemy.ext.asyncio import AsyncSession

## 响应类型

默认情况下，FastAPI 会自动将路径参数返回的 Python 对象（字典、列表、Pydantic 模型等），经有 jsonable_encoder 转换为 JSON 兼容格式，并包装为 JSONResponse 返回，这省去了手动序列化的步骤，让开发者能更专注于业务逻辑。
如果需要返回非 JSON 数据（如 HTML、文件流），FastAPI 提供了丰富的响应类型来返回不同的数据。

JSONResponse：默认响应，返回 JSON 数据。如：`return {"key": "value"}`。

HTMLResponse：返回 HTML 数据。如：`return HTMLResponse("<h1>Hello World</h1>")`。

PlantTextResponse：返回纯文本数据。如：`return PlainTextResponse("Hello World")`。

FileResponse：返回文件数据。如：`return FileResponse("path/to/file")`。
    - StreamableFile：流式响应。生成器函数返回数据。
    - RedirectResponse：重定向响应。如：`return RedirectResponse(url)`

### 响应文件格式

FileResponse 是 FastAPI 提供的专门用于高效返回文件内容（如图片、PDF、Excel、音频等）的响应类。它能智能处理文件路径、媒体类型推断、范围和缓存头部，是服务静态文件的推荐方式。

```py
from fastapi import FastAPI
from fastapi.responses import FileResponse

app = FastAPI()

@app.get("/file")
async def get_file():
  file_path = "./files/1.jpeg"
  return FileResponse(file_path)
```

### 自定义响应数据格式

response_model 是路径操作装饰器（如 @app.get 或 @app.post）的关键参数，它通过一个 Pydantic 模型来严格定义和约束 API 端点的输出格式。这一机制在提供自动数据验证和序列化的同时，更是保障数据安全性的第一道防线。

```py
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class News(BaseModel):
  id: int
  title: str
  content: str

@app.get("/news/{id}", response_model=News)
async def get_news(id: int):
  return {
    "id": id,
    "title": f"这是第{id}本书",
    "content": "这是一本好书"
  }
```

## 中间件概述

中间件（Middleware）是一个每次请求进入 FastAPI 应用是都会被执行的函数。

它在请求到达实际的路径操作（路由处理函数）之前运行，并且在响应返回给客户端之前在运行一次。

![img.png](./files/middleware.png)

### 中间件的作用

为每个请求添加统一的处理逻辑，如：记录请求日志、身份验证、跨域、设置响应头、性能监控等。

### 中间件的定义

中间件：函数的顶部使用装饰器 `@app.middleware("http")`

```py
from fastapi import FastAPI

app = FastAPI()

@app.middleware("http")
async def middleware(request, call_next):
  print("中间件开始执行")
  response = await call_next(request)
  print("中间件结束执行")
  return response
```

## 依赖注入

依赖注入（Dependency Injection）是 FastAPI 框架提供的一种依赖注入机制，它可以将依赖对象（如数据库连接、缓存对象等）注入到路径操作函数中，从而实现解耦和复用。

依赖项：可重用的组件（函数/类），负责提供某种功能或数据。

注入：FastAPI 自动帮你调用依赖项，并将结果“注入”到路径操作函数中。

优点：
1. 代码复用：一次编写，多处使用。
2. 解耦：业务逻辑与基础设施代码分离。
3. 易于测试：轻松地用模拟依赖替换真实依赖进行测试。

### 依赖注入的使用场景

1. 处理请求参数：从请求中提取和验证参数（路径参数、查询参数、请求体）。
2. 共享业务逻辑：抽取封装多个路由公用的逻辑代码。
3. 共享数据库连接：管理数据库会话的创建、使用、关闭等。
4. 安全和认证：验证用户身份、检查权限和角色要求等。

### 依赖注入的使用

```py
from fastapi import FastAPI, Depends

app = FastAPI()

async def common_parameters(skip: int = 0, limit: int = 100):
    return {"skip": skip, "limit": limit}

@app.get("/news/news_list")
async def get_news_list(common: dict = Depends(common_parameters)):
  return common
```

## SQLAlchemy 数据库

SQLAlchemy 是一个 Python 数据库工具，用于抽象数据库操作，并支持多种数据库。

###  安装

```bash
uv add "sqlalchemy[asyncio]" aiomysq greenlet
```

## 数据库操作

### 查询

核心语句：`await db.execute(select(模型类[如：Book]))`，返回一个 ORM 对象。

获取所有数据：`scalars().all()`。

获取单条数据：1. `scalars().first()`，2. `get(模型类[Book], 主键值[id])`。

### 查询条件

select(Book).where(条件1, 条件2, ...)

条件：

- 比较判断：==、>、<、>=、<=、!= 等

```
@app.get("/book/{id}")
async def get_book_list(id: int, db: AsyncSession = Depends(get_database)):
  result =  await db.execute(select(Book).where(Book.id == id))
  book = result.scalar_one_or_none()
  return book
```

- 模糊查询：like()
  - %：0 个、一个或多个字符。如：查询名称为 snsn，使用 s% 得到的结果为 snsn。
  - _：一个单个字符。如：查询名称为 snsn，使用 s_，得到的结果为 sn，即查询不到 snsn。

```
@app.get("/book/get_books")
async def get_book_list(db: AsyncSession = Depends(get_database)):
  result = await db.execute(select(Book).where(Book.author.like("吴%")))
  books = result.scalars().all()
  return books
```

- 与非查询：&、|、~
- 包含查询：in_()
- 逻辑查询：not_()
- 集合查询：any()、all()

### 聚合查询

聚合计算：func.方法(模型类.属性名)

- count：统计行数量。
- avg：求平均值。
- max：求最大值。
- min：求最小值。
- sum：求和。

```
@app.get("/books/count")
async def get_books_count(db: AsyncSession = Depends(get_database)):
  # result = await db.execute(select(func.count(Book.id)))
  # result = await db.execute(select(func.max(Book.price)))
  # result = await db.execute(select(func.sum(Book.price)))
  result = await db.execute(select(func.avg(Book.price)))
  count = result.scalar()
  return count
```

### 分页查询

方式：select().offset().limit()。

- offset：跳过指定数量的记录，offset 的值 = (当前页码 - 1) * 每页记录数 limit
- limit：指定返回的记录数量。

```
@app.get("/books/page/{page_num}/{page_size}")
async def get_books_by_page(page_num: int = Path(..., gt=0, le=100, description="页码"), page_size: int = Path(..., gt=0, le=100, description="每页数量"), db: AsyncSession = Depends(get_database)):
	skip = (page_num - 1) * page_size
	stmt = select(Book).offset(skip).limit(page_size)
	result = await db.execute(stmt)
	books = result.scalars().all()
	return  books
```

### 总结

核心思路：

- select() -> db.execute() -> 从 ORM 对象获取数据 -> 响应结果。
- db.get(模型类[Book], 主键值[id/name])

从 ORM 对象获取数据的方式：

- 获取所有数据：`scalars().all()`。
- 获取单条数据：
    - `scalars().first()`：提取第一条数据。
    - `scalar_one_or_none()`：提取一条数据，如果提取的数据不存在则返回 null。
    - `scalar()`：提取标量值（配合聚合查询使用）。

## 数据库操作 - 新增

核心步骤：定义 ORM 对象 -> 添加对象事务：`add(对象)` -> 提交到数据库：`commit()`。

```
@app.post("/book/add_book")
async def add_book(book: BookBase, db: AsyncSession = Depends(get_database)):
  # 获取 book 参数，创建 book 对象（__dict__ 返回 book 对象的属性字典）
  # **：表示展开运算，__dict__：标识将数据转为字典
  book_obj = Book(**book.__dict__)
  db.add(book_obj)
  await db.commit()
  return book
```

## 数据库操作 - 更新

核心步骤：查询 get -> 属性重新赋值 -> commit 提交到数据库。

```
@app.put("/book/update_book/{book_id}")
async def update_book(book_id: int, data: BookUpdate, db: AsyncSession = Depends(get_database)):
  # 1. 查找
  book = await db.get(Book, book_id)
  if book is None:
    return HttpException(status_code=404, detail="Book not found")
  # 2. 修改属性（重新赋值）
  book.bookname = data.bookname
  book.author = data.author
  book.price = data.price
  # 3. 提交
  await db.commit()
  return book
```

## 数据库操作 - 删除

核心步骤：查询 get -> delete 删除 -> commit 提交到数据库。

```
@app.delete("/book/delete_book/{book_id}")
async def delete_book(book_id: int, db: AsyncSession = Depends(get_database)):
  book = await db.get(Book, book_id)
  if book is None:
    return HttpException(status_code=404, detail="Book not found")
  await db.delete(book)
  await db.commit()
  return {"message": "Book deleted"}
```