from app.db.database import Base, engine

# Register all SQLAlchemy models
import app.models


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")


if __name__ == "__main__":
    create_tables()