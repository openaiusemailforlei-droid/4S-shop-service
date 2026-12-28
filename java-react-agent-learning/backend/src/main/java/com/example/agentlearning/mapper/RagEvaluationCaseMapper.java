package com.example.agentlearning.mapper;

import com.example.agentlearning.model.RagEvaluationCase;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis mapper for versioned RAG Golden Dataset cases. */
public interface RagEvaluationCaseMapper {

    List<RagEvaluationCase> findEnabledByVersion(
            @Param("knowledgeBaseId") String knowledgeBaseId,
            @Param("datasetVersion") String datasetVersion);
}
