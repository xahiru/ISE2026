package com.ebrms.common;

import java.time.LocalDateTime;
import java.util.List;
import org.springframework.http.HttpStatus;

public record ApiError(
        LocalDateTime timestamp,
        int status,
        String error,
        String message,
        String path,
        List<FieldErrorItem> fieldErrors) {

    public static ApiError of(HttpStatus status, String message, String path, List<FieldErrorItem> fieldErrors) {
        return new ApiError(
                LocalDateTime.now(),
                status.value(),
                status.getReasonPhrase(),
                message,
                path,
                fieldErrors == null ? List.of() : fieldErrors);
    }
}
