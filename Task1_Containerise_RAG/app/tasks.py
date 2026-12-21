
from app.celery_app import celery_app
import logging

logger = logging.getLogger("celery_tasks")


@celery_app.task(name="app.tasks.reindex_documents")
def reindex_documents():
    from app.main import init_qdrant

    init_qdrant()

    logger.info("Document indexing task completed")

    return {
        "status": "completed",
        "message": "RAG document indexing completed"
    }