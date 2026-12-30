package com.ebrms.user;

import com.ebrms.user.AuthDtos.CreateStaffRequest;
import com.ebrms.user.AuthDtos.UserResponse;
import com.ebrms.user.AuthDtos.UserStatusRequest;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/users")
public class AdminUserController {

    private final UserService userService;

    public AdminUserController(UserService userService) {
        this.userService = userService;
    }

    @GetMapping
    public List<UserResponse> list(
            @RequestParam(required = false) User.Role role,
            @RequestParam(required = false) User.Status status) {
        return userService.list(role, status);
    }

    @PostMapping("/maintenance-staff")
    @ResponseStatus(HttpStatus.CREATED)
    public UserResponse createMaintenanceStaff(@Valid @RequestBody CreateStaffRequest request) {
        return userService.createMaintenanceStaff(request);
    }

    @PatchMapping("/{id}/status")
    public UserResponse changeStatus(@PathVariable Long id, @Valid @RequestBody UserStatusRequest request) {
        return userService.changeStatus(id, request);
    }
}
