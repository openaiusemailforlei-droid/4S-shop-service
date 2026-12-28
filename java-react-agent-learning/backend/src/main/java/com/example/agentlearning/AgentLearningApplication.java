package com.example.agentlearning;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/** Application entry point for the Agent Learning Platform. */
@SpringBootApplication
@MapperScan("com.example.agentlearning.mapper")
public class AgentLearningApplication {

    public static void main(String[] args) {
        SpringApplication.run(AgentLearningApplication.class, args);
    }
}
