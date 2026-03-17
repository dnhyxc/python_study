# Path 定义路径参数的类型注解，Query 定义查询参数的类型注解, HTTPException 异常响应处理
from fastapi import FastAPI, Path, Query, HTTPException, Depends
# 用于 POST 等携带请求体的请求方式解析请求体参数，Field 定义请求体参数的类型注解
from pydantic import BaseModel, Field
# HTMLResponse 用于响应 HTML
from fastapi.responses import HTMLResponse
# FileResponse 用于响应文件
from fastapi.responses import FileResponse

app = FastAPI()

# 分页功能 -> skip: 跳过的记录数，limit：每页的记录数
@app.get("/news/news_list")
async def get_news_list(skip: int = Query(0, lt=100, deprecated="页码"), limit: int = Query(10, gt=0, le=100, description="每页返回的数量")):
    return {"skip": skip, "limit": limit, "msg":f"这是第{skip}页"}

@app.get("/")
async def root():
    return {"message": "Hello World 666"}


@app.get("/hello")
async def root():
    return {"message": "Hello FastAPI"}

@app.get("/book/{id}")
async def get_book(id: int = Path(..., gt=0, le=101, description="书籍id，取值范围：1～101")):
    return {"id": id, "title": f"这是id为{id}的书"}

@app.get("/author/{name}")
async def get_name(name: str = Path(..., max_length=10, min_length=2, description="书籍的作者，取值范围：2～10")):
    return {"msg": f"这本书的作者是：{name}"}

@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}

# 注册：用户名和密码 -> str
class User(BaseModel):
    username: str = Field(default="admin", min_length=2, max_length=10, description="用户名，长度要求 2 ～ 10 个字")
    password: str = Field(min_length=3, max_length=20, description="密码，长度要求 3 ～ 20 个字")

@app.post("/register")
async def register(user: User):
    return {"username": user.username, "password": user.password}

# 响应 HTML 对象
@app.get("/html", response_class=HTMLResponse)
async def get_html():
    return "<h1>hello dnhyxc<h1>"

# 响应文件对象
@app.get("/file")
async def get_file():
    path = "./files/snsn.jpg"
    return FileResponse(path)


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

@app.get("/newsById/{id}")
async def get_news(id: int):
  id_init = [1, 2, 3, 4, 5, 6]
  if id in id_init:
    return {
      "id": id,
      "title": f"这是第{id}本书",
      "content": "这是一本好书"
    }
  else:
    return HTTPException(status_code=404, detail="没有此id")


# 多个中间件的执行顺序是自下而上的执行顺序
# 中间件2开始执行
# 中间件1开始执行
# 中间件1结束执行
# 中间件2结束执行
@app.middleware("http")
async def middleware(request, call_next):
  print("中间件1开始执行")
  response = await call_next(request)
  print("中间件1结束执行")
  return response

@app.middleware("http")
async def middleware2(request, call_next):
  print("中间件2开始执行")
  response = await call_next(request)
  print("中间件2结束执行")
  return response


# 定义依赖项
async def common_parameters(skip: int = Query(0, ge=0, description="页码"), limit: int = Query(20, le=100, description="每页返回的数量")):
    return {"skip": skip, "limit": limit}

# 注入依赖项 Depends(common_parameters)
@app.get("/prompt/prompt_list")
async def get_news_list(common: dict = Depends(common_parameters)):
    return common

# 注入依赖项 Depends(common_parameters)
@app.get("/user/user_list")
async def get_user_list(common: dict = Depends(common_parameters)):
    return common
