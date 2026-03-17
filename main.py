# Path 定义路径参数的类型注解，Query 定义查询参数的类型注解, HTTPException 异常响应处理
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, Depends, Path, HTTPException
from sqlalchemy import DateTime, func, String, Float, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from pydantic import BaseModel

# 1. 创建异步引擎
SASYNC_DATABASE_URL = "mysql+aiomysql://root:example@127.0.0.1:3099/fastapi_db?charset=utf8"
async_engine = create_async_engine(
	SASYNC_DATABASE_URL,
	echo=True, # 打印日志
	pool_size=10, # 连接池大小
	max_overflow=20, # 连接池溢出时最大连接数
)

# 2. 定义模型类：基类 + 表对应的模型类
# 基类：创建时间、更新时间；书籍表：id、书名、作者、价格、出版社
class Base(DeclarativeBase):
	create_time: Mapped[datetime] = mapped_column(DateTime, insert_default=func.now(), default=func.now, comment="创建时间")
	update_time: Mapped[datetime] = mapped_column(DateTime, insert_default=func.now(), default=func.now, onupdate=func.now(), comment="更新时间")

class Book(Base):
	__tablename__ = "book"
	id: Mapped[int] = mapped_column(primary_key=True, comment="书籍id")
	bookname: Mapped[str] = mapped_column(String(255), comment="书名")
	author: Mapped[str] = mapped_column(String(255), comment="作者")
	price: Mapped[float] = mapped_column(Float, comment="价格")
	publisher: Mapped[str] = mapped_column(String(255), comment="出版社")

# 3. 建表：定义函数建表 -> FastAPI 启动的时候调用建表函数
async def create_table():
	# 获取异步引擎，创建事务 - 建表
	# async with async_engine.begin() as conn:
	# 	# 使用 Base 模型类的元数据创建
	# 	await conn.run_sync(Base.metadata.create_all)
	# 使用异步连接建表
	async with async_engine.connect() as conn:
		await conn.run_sync(Base.metadata.create_all)
		await conn.commit()

# @app.on_event("startup")
# async def startup():
# 	await create_table()

# 4. 定义 lifespan 上下文管理器
@asynccontextmanager
async def lifespan(app: FastAPI):
	# 启动时执行
	await create_table()
	yield
	# 关闭时执行（如果需要清理资源）
	await async_engine.dispose()

# 5. 创建 FastAPI 应用，传入 lifespan
app = FastAPI(lifespan=lifespan)

# 需求：查询功能的接口，查询图书 -> 依赖注入：创建依赖项获取数据库会话 + Depends 注入路由处理函数
AsyncSessionLocal = async_sessionmaker(
	bind=async_engine, # 绑定数据库引擎
	class_=AsyncSession, # 指定会话类，默认为 Session，设置为 AsyncSession 后，会话类变为异步会话类
	expire_on_commit=False # 提交后会话不过期，不会重新查询数据库
)

async def get_database():
	async with AsyncSessionLocal() as session:
		try:
			yield session # 返回数据库会话给路由处理函数
			await session.commit() # 提交事务
		except:
			await session.rollback() # 有异常，回滚事务
			raise
		finally:
			await session.close() # 关闭会话

@app.get("/book/books")
async def get_books(db: AsyncSession = Depends(get_database)):
	result = await db.execute(select(Book))
	# 查询所有
	# book = result.scalars().all()
	# 查询单条
	# book = result.scalars().first()

	# 通过 get 查询
	book = await db.get(Book, 1)
	return book

@app.get("/book/{id}")
async def get_book(id: int, db: AsyncSession = Depends(get_database)):
	result = await db.execute(select(Book).where(Book.id == id))
	book =  result.scalar_one_or_none()
	return  book

@app.get("/book_price/{price}")
async def get_book(price: float, db: AsyncSession = Depends(get_database)):
	result = await db.execute(select(Book).where(Book.price >= price))
	books =  result.scalars().all()
	return  books

# 模糊查询
@app.get("/book_search/{author}")
async def get_book(author: str, db: AsyncSession = Depends(get_database)):
	# result = await db.execute(select(Book).where(Book.author.like(f"{author}%")))
	# result = await db.execute(select(Book).where(Book.author.like(f"{author}_")))
	# result = await db.execute(select(Book).where(and_(Book.author.like(f"{author}%")),(Book.price > 100)))
	# result = await db.execute(select(Book).where((Book.author.like(f"{author}_")) & (Book.price > 100))) # & 等于 and_
	# result = await db.execute(select(Book).where((Book.author.like(f"{author}_")) | (Book.price > 100))) # | 等于 or_

	id_list = [1, 5]
	# in_：查找 id 包含在 id_list 中的数据
	result = await db.execute(select(Book).where(Book.id.in_(id_list)))
	books =  result.scalars().all()
	return  books

# 分页查询
@app.get("/books/page/{page_num}/{page_size}")
async def get_books_by_page(page_num: int = Path(..., gt=0, le=100, description="页码"), page_size: int = Path(..., gt=0, le=100, description="每页数量"), db: AsyncSession = Depends(get_database)):
	skip = (page_num - 1) * page_size
	stmt = select(Book).offset(skip).limit(page_size)
	result = await db.execute(stmt)
	books = result.scalars().all()
	return  books

# 聚合查询
@app.get("/books/count")
async def get_books_count(db: AsyncSession = Depends(get_database)):
	# result = await db.execute(select(func.count(Book.id)))
  # result = await db.execute(select(func.max(Book.price)))
	# result = await db.execute(select(func.avg(Book.price)))
	result = await db.execute(select(func.sum(Book.price)))
	count = result.scalar()
	return count

# 定义请求体参数类，它需要继承 BaseModel 这个基类
class BookBase(BaseModel):
	id: int
	bookname: str
	author: str
	price: float
	publisher: str

# 添加
@app.post("/book/add_book")
async def add_book(book: BookBase, db: AsyncSession = Depends(get_database)):
	# ORM 对象 -> add -> commit
	book_obj = Book(**book.__dict__) # 转换为 ORM 对象进行添加
	db.add(book_obj)
	await db.commit()
	return book

class BookUpdate(BaseModel):
	bookname: str
	author: str
	price: float
	publisher: str

# 更新
@app.put("/book/update_book/{book_id}")
async def update_book(book_id: int, data: BookUpdate, db: AsyncSession = Depends(get_database)):
	# 1. 查找
	book = await db.get(Book, book_id)
	if book is None:
		return HTTPException(status_code=404, detail="Book not found")
	# 2. 修改属性（重新赋值）
	book.bookname = data.bookname
	book.author = data.author
	book.price = data.price
	book.publisher = data.publisher
	# 3. 提交
	await db.commit()
	return book

# 删除
@app.delete("/book/delete_book/{book_id}")
async def delete_book(book_id: int, db: AsyncSession = Depends(get_database)):
	book = await db.get(Book, book_id)
	if book is None:
		return HTTPException(status_code=404, detail="Book not found")
	await db.delete(book)
	await db.commit()
	return {"message": "Book deleted"}