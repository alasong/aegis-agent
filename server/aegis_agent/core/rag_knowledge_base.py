"""
RAGKnowledgeBase - RAG 知识库增强模块

提供向量检索、文档加载、上下文构建能力
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass
import os


@dataclass
class Document:
    """文档结构"""
    content: str
    metadata: Dict[str, Any]
    source: str
    score: float = 0.0


class RAGKnowledgeBase:
    """RAG 知识库"""

    def __init__(
        self,
        kb_path: Optional[str] = None,
        embedding_model: str = "text-embedding-ada-002",
        top_k: int = 5
    ):
        """
        Args:
            kb_path: 知识库路径
            embedding_model: 嵌入模型
            top_k: 检索数量
        """
        self.kb_path = kb_path or os.path.expanduser("~/.claude/knowledge")
        self.embedding_model = embedding_model
        self.top_k = top_k
        self._documents: List[Document] = []
        self._embeddings: List[List[float]] = []
        self._initialized = False

    def load_documents(self, path: str) -> int:
        """
        加载文档

        Args:
            path: 文档路径（文件或目录）

        Returns:
            int: 加载的文档数量
        """
        import glob

        count = 0
        path = os.path.expanduser(path)

        if os.path.isfile(path):
            files = [path]
        else:
            files = glob.glob(f"{path}/**/*.md", recursive=True)
            files.extend(glob.glob(f"{path}/**/*.txt", recursive=True))

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # 分块（简单按段落分）
                chunks = self._chunk_text(content, max_length=500)

                for i, chunk in enumerate(chunks):
                    doc = Document(
                        content=chunk,
                        metadata={"file": file_path, "chunk": i},
                        source=file_path
                    )
                    self._documents.append(doc)
                    count += 1

            except Exception as e:
                print(f"[RAG] 加载文件失败 {file_path}: {e}")

        self._initialized = True
        return count

    def _chunk_text(self, text: str, max_length: int = 500) -> List[str]:
        """文本分块"""
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            if len(current_chunk) + len(para) < max_length:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = para + "\n\n"

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    def search(self, query: str, top_k: Optional[int] = None) -> List[Document]:
        """
        检索相关文档

        Args:
            query: 查询文本
            top_k: 返回数量

        Returns:
            List[Document]: 相关文档列表
        """
        top_k = top_k or self.top_k

        if not self._initialized or not self._documents:
            return []

        # 简单关键词匹配（可替换为向量检索）
        results = []
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        for doc in self._documents:
            content_lower = doc.content.lower()
            # 计算关键词重叠
            content_terms = set(content_lower.split())
            overlap = len(query_terms & content_terms)
            if overlap > 0:
                score = overlap / len(query_terms)
                doc.score = score
                results.append(doc)

        # 按分数排序
        results.sort(key=lambda x: x.score, reverse=True)

        return results[:top_k]

    def build_context(self, documents: List[Document], max_length: int = 2000) -> str:
        """
        构建上下文

        Args:
            documents: 文档列表
            max_length: 最大长度

        Returns:
            str: 格式化的上下文
        """
        if not documents:
            return ""

        context_parts = []
        total_length = 0

        for i, doc in enumerate(documents):
            part = f"[文档{i+1}] (来源: {doc.source})\n{doc.content}\n"

            if total_length + len(part) > max_length:
                break

            context_parts.append(part)
            total_length += len(part)

        return "\n---\n".join(context_parts)

    def enhance_query(self, query: str) -> str:
        """
        增强查询（RAG检索 + 上下文构建）

        Args:
            query: 原始查询

        Returns:
            str: 带上下文的增强查询
        """
        docs = self.search(query)
        if not docs:
            return query

        context = self.build_context(docs)

        return f"""参考以下知识库内容：

{context}

---

用户问题：{query}

请基于以上知识库内容回答问题，并标注信息来源。"""

    def add_document(self, content: str, source: str = "manual", metadata: Dict = None):
        """
        添加单个文档

        Args:
            content: 文档内容
            source: 来源
            metadata: 元数据
        """
        doc = Document(
            content=content,
            metadata=metadata or {},
            source=source
        )
        self._documents.append(doc)
        self._initialized = True

    def clear(self):
        """清空知识库"""
        self._documents.clear()
        self._embeddings.clear()
        self._initialized = False

    def stats(self) -> Dict[str, Any]:
        """获取知识库统计"""
        return {
            "document_count": len(self._documents),
            "initialized": self._initialized,
            "kb_path": self.kb_path
        }


# 全局知识库实例
_global_kb: Optional[RAGKnowledgeBase] = None


def get_knowledge_base() -> RAGKnowledgeBase:
    """获取全局知识库实例"""
    global _global_kb
    if _global_kb is None:
        _global_kb = RAGKnowledgeBase()
    return _global_kb