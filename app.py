import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate 
from pymongo import MongoClient
import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
load_dotenv()
api_key=os.getenv("GROQ_API_KEY")
mongo_uri=os.getenv("MONGODB_URI")
client=MongoClient(mongo_uri)
db=client["chatbot"]
collection=db["users"]
app= FastAPI()
class ChatRequest(BaseModel):
     user_id : str
     question : str
app.add_middleware(
     CORSMiddleware,
     allow_origins=["*"],
     allow_headers=["*"],
     allow_methods=["*"],
     allow_credentials=True
)
prompt=ChatPromptTemplate.from_messages(
  [ ("system","You are a student's study assistant"),
    ("placeholder", "{history}"),
    ("user","{question}")
   ]
)
llm=ChatGroq(api_key=api_key, model="openai/gpt-oss-20b")
chain= prompt | llm

def get_history(user_id):
     chats=collection.find({"user_id":user_id}).sort("timestamp", 1)
     history = []
     for chatbot in chats:
          history.append((chatbot["role"],chatbot["message"]))
     return history
@app.get("/")
def home():
     return {"message": "Welcome to Study Bot API!"}
@app.post("/chat")
def chat(request : ChatRequest):
      history = get_history(request.user_id)
      response=chain.invoke({"history": history , "question":request.question})
      collection.insert_one({
          "user_id": request.user_id,
            "role" : "user",
            "message" : request.question,
            "timestamp" : datetime.datetime.now(datetime.timezone.utc)
      })
      collection.insert_one({
          "user_id": request.user_id,
            "role" : "assistant",
            "message" : response.content,
            "timestamp" : datetime.datetime.now(datetime.timezone.utc)
      })
      return { "response": response.content}
