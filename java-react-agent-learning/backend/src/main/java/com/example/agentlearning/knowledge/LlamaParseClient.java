package com.example.agentlearning.knowledge;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.time.Duration;
import java.util.Map;

/**
 * Optional LlamaParse REST client for complex documents.
 * The integration is disabled unless LLAMA_CLOUD_API_KEY is configured.
 */
@Component
public class LlamaParseClient {

    private static final String API_BASE_URL = "https://api.cloud.llamaindex.ai";
    private final String apiKey;
    private final RestClient restClient;

    public LlamaParseClient(@Value("${LLAMA_CLOUD_API_KEY:}") String apiKey) {
        this.apiKey = apiKey;
        this.restClient = RestClient.builder().baseUrl(API_BASE_URL)
                .defaultHeader("Accept", MediaType.APPLICATION_JSON_VALUE).build();
    }

    public boolean isConfigured() {
        return apiKey != null && !apiKey.isBlank();
    }

    /**
     * Uploads a file, starts a parse job, and polls until Markdown is ready.
     * The polling window is intentionally bounded to avoid tying up a request indefinitely.
     */
    public String parse(MultipartFile file) throws IOException {
        if (!isConfigured()) {
            throw new IllegalStateException("解析 PDF / Office 文件需要配置 LLAMA_CLOUD_API_KEY");
        }

        ByteArrayResource resource = new ByteArrayResource(file.getBytes()) {
            @Override
            public String getFilename() {
                return file.getOriginalFilename() == null ? "document.bin" : file.getOriginalFilename();
            }
        };
        MultiValueMap<String, Object> form = new LinkedMultiValueMap<>();
        form.add("purpose", "parse");
        form.add("file", resource);

        JsonNode uploaded = restClient.post()
                .uri("/api/v1/beta/files")
                .header("Authorization", "Bearer " + apiKey)
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(form)
                .retrieve()
                .body(JsonNode.class);
        String fileId = requiredText(uploaded, "id", "file_id");

        JsonNode started = restClient.post()
                .uri("/api/v2/parse")
                .header("Authorization", "Bearer " + apiKey)
                .contentType(MediaType.APPLICATION_JSON)
                .body(Map.of("file_id", fileId, "tier", "agentic", "version", "latest"))
                .retrieve()
                .body(JsonNode.class);
        String jobId = requiredText(started, "job_id", "id");

        long deadline = System.nanoTime() + Duration.ofSeconds(90).toNanos();
        while (System.nanoTime() < deadline) {
            JsonNode job = restClient.get()
                    .uri("/api/v2/parse/{jobId}?expand=markdown", jobId)
                    .header("Authorization", "Bearer " + apiKey)
                    .retrieve()
                    .body(JsonNode.class);
            String status = job == null ? "" : job.path("status").asText("");
            if ("COMPLETED".equalsIgnoreCase(status) || "SUCCESS".equalsIgnoreCase(status)) {
                String markdown = firstText(job, "markdown", "result.markdown", "result.text");
                if (!markdown.isBlank()) {
                    return markdown;
                }
                throw new IllegalStateException("LlamaParse 已完成，但响应中没有 Markdown 内容");
            }
            if ("FAILED".equalsIgnoreCase(status) || "ERROR".equalsIgnoreCase(status)) {
                throw new IllegalStateException("LlamaParse 文档解析失败: " + job.path("error").asText("unknown error"));
            }
            try {
                Thread.sleep(2_000);
            } catch (InterruptedException exception) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException("等待 LlamaParse 结果时线程被中断", exception);
            }
        }
        throw new IllegalStateException("LlamaParse 解析超时，请稍后在文档管理中重新提交");
    }

    private String requiredText(JsonNode node, String primary, String fallback) {
        String value = firstText(node, primary, fallback);
        if (value.isBlank()) {
            throw new IllegalStateException("LlamaParse 响应缺少字段: " + primary);
        }
        return value;
    }

    private String firstText(JsonNode node, String... paths) {
        if (node == null) {
            return "";
        }
        for (String path : paths) {
            String value = node.at(toJsonPointer(path)).asText("");
            if (value.isBlank() && !path.contains(".")) {
                value = node.path(path).asText("");
            }
            if (!value.isBlank()) {
                return value;
            }
        }
        return "";
    }

    private String toJsonPointer(String dottedPath) {
        return "/" + String.join("/", dottedPath.split("\\."));
    }
}
