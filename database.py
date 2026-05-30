import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, Integer, String, Float, Numeric
from sqlalchemy.orm import sessionmaker, Mapped, mapped_column, declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE URL is missing.")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 1. Define active loan/debt ledger schema
class ActiveLoan(Base):
    __tablename__ = "active_loans"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True)
    
    bank_name: Mapped[str] = mapped_column(
        String, 
        nullable=False)
    
    loan_type: Mapped[str] = mapped_column(
        String,
        nullable=False
    )
    outstanding_balance:Mapped[Numeric] = mapped_column(
        Numeric(12,2),
        nullable=False
    )
    
    roi:Mapped[float] = mapped_column(
        Float,
        nullable=False
    ) # Rate of Interest

    monthly_emi:Mapped[Numeric] = mapped_column(
        Numeric(12,2),
        nullable=False
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)

    thread_id: Mapped[str] = mapped_column(
        String,
        index=True,
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    message_text: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

# Initialize local tables and seed data framework
Base.metadata.create_all(bind=engine)