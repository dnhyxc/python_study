## 数据库操作 - 新增

核心步骤：定义 ORM 对象 -> 添加对象事务：`add(对象)` -> 提交到数据库：`commit()`。

```python
@app.post("/book/add_book")
async def add_book(book: BookBase, db: AsyncSession = Depends(get_database)):
  # 获取 book 参数，创建 book 对象（__dict__ 返回 book 对象的属性字典）
  book_obj = Book(**book.dict())
  db.add(book_obj)
  await db.commit()
  return book
```