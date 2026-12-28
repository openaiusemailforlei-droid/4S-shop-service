package com.example.agentlearning.knowledge;

import com.example.agentlearning.model.KnowledgeSearchHit;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import io.milvus.v2.client.ConnectConfig;
import io.milvus.v2.client.MilvusClientV2;
import io.milvus.v2.common.DataType;
import io.milvus.v2.common.IndexParam;
import io.milvus.v2.service.collection.request.AddFieldReq;
import io.milvus.v2.service.collection.request.CreateCollectionReq;
import io.milvus.v2.service.collection.request.HasCollectionReq;
import io.milvus.v2.service.collection.request.LoadCollectionReq;
import io.milvus.v2.service.vector.request.UpsertReq;
import io.milvus.v2.service.vector.request.DeleteReq;
import io.milvus.v2.service.vector.request.SearchReq;
import io.milvus.v2.service.vector.request.data.FloatVec;
import io.milvus.v2.service.vector.response.SearchResp;
import org.springframework.ai.embedding.EmbeddingModel;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

import jakarta.annotation.PreDestroy;
import jakarta.annotation.PostConstruct;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;

/**
 * Optional Milvus adapter using the official Java V2 SDK.
 * It is activated only when agent.rag.vector-enabled=true.
 */
@Component
@ConditionalOnProperty(prefix = "agent.rag", name = "vector-enabled", havingValue = "true")
public class MilvusKnowledgeVectorStore {

    private static final String COLLECTION = "agent_knowledge_chunks";
    private static final int VECTOR_DIMENSION = 1536;

    private final EmbeddingModel embeddingModel;
    private final MilvusClientV2 client;
    private final Gson gson = new Gson();

    public MilvusKnowledgeVectorStore(
            EmbeddingModel embeddingModel,
            @Value("${MILVUS_URI:http://localhost:19530}") String uri,
            @Value("${MILVUS_TOKEN:root:Milvus}") String token) {
        this.embeddingModel = embeddingModel;
        this.client = new MilvusClientV2(ConnectConfig.builder().uri(uri).token(token).build());
    }

    @PostConstruct
    public void initializeCollection() {
        boolean exists = client.hasCollection(HasCollectionReq.builder().collectionName(COLLECTION).build());
        if (!exists) {
            CreateCollectionReq.CollectionSchema schema = MilvusClientV2.CreateSchema();
            schema.addField(AddFieldReq.builder().fieldName("id").dataType(DataType.VarChar)
                    .isPrimaryKey(true).autoID(false).maxLength(160).build());
            schema.addField(AddFieldReq.builder().fieldName("knowledge_base_id").dataType(DataType.VarChar).maxLength(120).build());
            schema.addField(AddFieldReq.builder().fieldName("document_id").dataType(DataType.VarChar).maxLength(80).build());
            schema.addField(AddFieldReq.builder().fieldName("chunk_index").dataType(DataType.Int64).build());
            schema.addField(AddFieldReq.builder().fieldName("text").dataType(DataType.VarChar).maxLength(65535).build());
            schema.addField(AddFieldReq.builder().fieldName("embedding").dataType(DataType.FloatVector)
                    .dimension(VECTOR_DIMENSION).build());

            IndexParam index = IndexParam.builder().fieldName("embedding")
                    .metricType(IndexParam.MetricType.COSINE).build();
            client.createCollection(CreateCollectionReq.builder().collectionName(COLLECTION)
                    .collectionSchema(schema).indexParams(Collections.singletonList(index)).build());
        }
        client.loadCollection(LoadCollectionReq.builder().collectionName(COLLECTION).build());
    }

    /** Creates deterministic primary keys so re-indexing the same document chunk is safe. */
    public void index(String knowledgeBaseId, String documentId, List<String> chunks) {
        List<JsonObject> rows = new ArrayList<>();
        for (int index = 0; index < chunks.size(); index++) {
            String text = chunks.get(index);
            float[] embedding = embeddingModel.embed(text);
            if (embedding.length != VECTOR_DIMENSION) {
                throw new IllegalStateException("Embedding dimension mismatch. Expected " + VECTOR_DIMENSION
                        + " but received " + embedding.length);
            }
            JsonObject row = new JsonObject();
            row.addProperty("id", documentId + "_" + index);
            row.addProperty("knowledge_base_id", knowledgeBaseId);
            row.addProperty("document_id", documentId);
            row.addProperty("chunk_index", index);
            row.addProperty("text", text);
            row.add("embedding", gson.toJsonTree(embedding));
            rows.add(row);
        }
        if (!rows.isEmpty()) {
            client.upsert(UpsertReq.builder().collectionName(COLLECTION).data(rows).build());
        }
    }

    /** Removes every vector chunk that belongs to a deleted source document. */
    public void deleteDocument(String knowledgeBaseId, String documentId) {
        client.delete(DeleteReq.builder().collectionName(COLLECTION)
                .filter("knowledge_base_id == '" + knowledgeBaseId + "' and document_id == '" + documentId + "'")
                .build());
    }

    /** Returns structured vector hits so the caller can fuse them with keyword results. */
    public List<KnowledgeSearchHit> searchHits(String knowledgeBaseId, String query, int limit) {
        float[] queryEmbedding = embeddingModel.embed(query);
        SearchReq request = SearchReq.builder()
                .collectionName(COLLECTION)
                .data(Collections.singletonList(new FloatVec(queryEmbedding)))
                .annsField("embedding")
                .filter("knowledge_base_id == '" + knowledgeBaseId + "'")
                .outputFields(List.of("id", "text", "document_id", "chunk_index"))
                .topK(limit)
                .build();
        SearchResp response = client.search(request);
        List<KnowledgeSearchHit> results = new ArrayList<>();
        for (List<SearchResp.SearchResult> group : response.getSearchResults()) {
            for (SearchResp.SearchResult hit : group) {
                Map<String, Object> entity = hit.getEntity();
                Object text = entity.get("text");
                Object documentId = entity.get("document_id");
                Object chunkIndex = entity.get("chunk_index");
                if (text != null && documentId != null && chunkIndex instanceof Number number) {
                    results.add(new KnowledgeSearchHit(
                            String.valueOf(entity.get("id")),
                            String.valueOf(documentId),
                            number.intValue(),
                            String.valueOf(text),
                            hit.getScore().doubleValue(),
                            "VECTOR"
                    ));
                }
            }
        }
        return results;
    }

    /** Backwards-compatible text-only vector search helper. */
    public List<String> search(String knowledgeBaseId, String query, int limit) {
        return searchHits(knowledgeBaseId, query, limit).stream()
                .map(hit -> "[score=" + hit.score() + ", document=" + hit.documentId()
                        + ", chunk=" + hit.chunkIndex() + "] " + hit.content())
                .toList();
    }

    @PreDestroy
    public void close() {
        client.close();
    }
}
