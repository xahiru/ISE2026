package com.ebrms.user;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

public final class AuthDtos {

    private AuthDtos() {
    }

    public record RegisterRequest(
            @NotBlank @Size(min = 4, max = 50)
            @Pattern(regexp = "^[A-Za-z0-9_]+$", message = "must contain only letters, digits, and underscores")
            String username,
            @NotBlank @Email @Size(max = 255) String email,
            @NotBlank @Size(max = 100) String fullName,
            @NotBlank @Pattern(regexp = "^[0-9+\\- ]{7,20}$", message = "must be a valid phone number")
            String phone,
            @NotBlank @Size(min = 8, max = 72) String password) {
    }

    public record LoginRequest(@NotBlank String username, @NotBlank String password) {
    }

    public record AuthResponse(String token, String tokenType, long expiresIn, UserResponse user) {
    }

    public record UserResponse(
            Long id,
            String username,
            String email,
            String fullName,
            String phone,
            String role,
            String status) {

        public static UserResponse from(User user) {
            return new UserResponse(
                    user.getId(),
                    user.getUsername(),
                    user.getEmail(),
                    user.getFullName(),
                    user.getPhone(),
                    user.getRole().name(),
                    user.getStatus().name());
        }
    }

    public record UpdateProfileRequest(
            @NotBlank @Size(max = 100) String fullName,
            @NotBlank @Pattern(regexp = "^[0-9+\\- ]{7,20}$", message = "must be a valid phone number")
            String phone,
            @NotBlank @Email @Size(max = 255) String email) {
    }

    public record ChangePasswordRequest(
            @NotBlank String currentPassword,
            @NotBlank @Size(min = 8, max = 72) String newPassword) {
    }

    public record CreateStaffRequest(
            @NotBlank @Size(min = 4, max = 50)
            @Pattern(regexp = "^[A-Za-z0-9_]+$", message = "must contain only letters, digits, and underscores")
            String username,
            @NotBlank @Email @Size(max = 255) String email,
            @NotBlank @Size(max = 100) String fullName,
            @NotBlank @Pattern(regexp = "^[0-9+\\- ]{7,20}$", message = "must be a valid phone number")
            String phone,
            @NotBlank @Size(min = 8, max = 72) String password) {
    }

    public record UserStatusRequest(@NotNull User.Status status) {
    }
}
