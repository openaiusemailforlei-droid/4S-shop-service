package com.example.agentlearning.knowledge;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.time.Duration;
import java.util.Map;

/** Optional LlamaParse REST client for PDF and Office documents. */
@Component
public class LlamaParseClient {

    private static final String API_BASE_URL = "https://api.cloud.llamaindex.ai";
    private static final Duration PARSE_TIMEOUT = Duration.ofSeconds(90);

    private final String apiKey;
    private final RestClient restClient;

    public LlamaParseClient(@Value("${LLAMA_CLOUD_API_KEY:}") String apiKey) {
        this.apiKey = apiKey;
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(Duration.ofSeconds(10));
        requestFactory.setReadTimeout(Duration.ofSeconds(25));
        this.restClient = RestClient.builder()
                .baseUrl(API_BASE_URL)
                .requestFactory(requestFactory)
                .defaultHeader("Accept", MediaType.APPLICATION_JSON_VALUE)
                .build();
    }

    public boolean isConfigured() {
        return apiKey != null && !apiKey.isBlank();
    }

    /**
     * Uploads a file, starts a Parse job and polls its result.
     * The remote call has bounded HTTP timeouts and a separate overall polling deadline.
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
        String jobId = requiredText(started, "id", "job_id");

        long deadline = System.nanoTime() + PARSE_TIMEOUT.toNanos();
        while (System.nanoTime() < deadline) {
            JsonNode response = restClient.get()
                    .uri("/api/v2/parse/{jobId}?expand=markdown", jobId)
                    .header("Authorization", "Bearer " + apiKey)
                    .retrieve()
                    .body(JsonNode.class);

            // The Parse GET response nests job status under "job.status".
            String status = response == null ? "" : response.path("job").path("status").asText("");
            if ("COMPLETED".equalsIgnoreCase(status)) {
                String markdown = extractMarkdown(response);
                if (!markdown.isBlank()) {
                    return markdown;
                }
                throw new IllegalStateException("LlamaParse 已完成，但响应中没有 Markdown 页面内容");
            }
            if ("FAILED".equalsIgnoreCase(status) || "CANCELLED".equalsIgnoreCase(status)) {
                String reason = response.path("job").path("error_message").asText("unknown error");
                throw new IllegalStateException("LlamaParse 文档解析失败: " + reason);
            }
            sleepBeforePolling();
        }
        throw new IllegalStateException("LlamaParse 解析超过 90 秒，请稍后重新提交");
    }

    private String extractMarkdown(JsonNode response) {
        JsonNode markdown = response.path("markdown");
        if (markdown.isTextual()) {
            return markdown.asText();
        }
        JsonNode pages = markdown.path("pages");
        if (!pages.isArray()) {
            return "";
        }
        StringBuilder result = new StringBuilder();
        for (JsonNode page : pages) {
            if (page.has("success") && !page.path("success").asBoolean()) {
                continue;
            }
            String pageMarkdown = page.path("markdown").asText("");
            if (!pageMarkdown.isBlank()) {
                if (!result.isEmpty()) {
                    result.append("\n\n");
                }
                result.append(pageMarkdown);
            }
        }
        return result.toString();
    }

    private void sleepBeforePolling() {
        try {
            Thread.sleep(2_000);
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("等待 LlamaParse 结果时线程被中断", exception);
        }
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
