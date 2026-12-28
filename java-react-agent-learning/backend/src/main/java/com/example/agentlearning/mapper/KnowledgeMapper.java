package com.example.agentlearning.mapper;

import com.example.agentlearning.model.KnowledgeChunk;
import com.example.agentlearning.model.KnowledgeDocument;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis contract for document metadata and text chunk retrieval. */
public interface KnowledgeMapper {
    void insertDocument(@Param("document") KnowledgeDocument document);
    void updateDocumentStatus(@Param("id") String id, @Param("status") String status,
                              @Param("chunkCount") int chunkCount, @Param("errorMessage") String errorMessage);
    void insertChunk(@Param("documentId") String documentId, @Param("knowledgeBaseId") String knowledgeBaseId,
                     @Param("chunkIndex") int chunkIndex, @Param("content") String content);
    List<KnowledgeDocument> findDocuments(@Param("knowledgeBaseId") String knowledgeBaseId);
    List<KnowledgeChunk> searchChunks(@Param("knowledgeBaseId") String knowledgeBaseId,
                                      @Param("query") String query, @Param("limit") int limit);
    int deleteDocument(@Param("id") String id, @Param("knowledgeBaseId") String knowledgeBaseId);
}
