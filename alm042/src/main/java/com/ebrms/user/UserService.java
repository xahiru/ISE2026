package com.ebrms.user;

import com.ebrms.common.ConflictException;
import com.ebrms.common.ResourceNotFoundException;
import com.ebrms.user.AuthDtos.CreateStaffRequest;
import com.ebrms.user.AuthDtos.UserResponse;
import com.ebrms.user.AuthDtos.UserStatusRequest;
import java.util.List;
import java.util.Locale;
import org.springframework.data.domain.Sort;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class UserService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;

    public UserService(UserRepository userRepository, PasswordEncoder passwordEncoder) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Transactional(readOnly = true)
    public List<UserResponse> list(User.Role role, User.Status status) {
        return userRepository.findAll(Sort.by("username")).stream()
                .filter(user -> role == null || user.getRole() == role)
                .filter(user -> status == null || user.getStatus() == status)
                .map(UserResponse::from)
                .toList();
    }

    @Transactional
    public UserResponse createMaintenanceStaff(CreateStaffRequest request) {
        String username = request.username().trim();
        String email = request.email().trim().toLowerCase(Locale.ROOT);
        if (userRepository.existsByUsername(username)) {
            throw new ConflictException("Username is already in use");
        }
        if (userRepository.existsByEmail(email)) {
            throw new ConflictException("Email is already in use");
        }

        User user = new User();
        user.setUsername(username);
        user.setEmail(email);
        user.setPasswordHash(passwordEncoder.encode(request.password()));
        user.setFullName(request.fullName().trim());
        user.setPhone(request.phone().trim());
        user.setRole(User.Role.MAINTENANCE_STAFF);
        user.setStatus(User.Status.ACTIVE);
        return UserResponse.from(userRepository.save(user));
    }

    @Transactional
    public UserResponse changeStatus(Long userId, UserStatusRequest request) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
        user.setStatus(request.status());
        return UserResponse.from(userRepository.save(user));
    }
}
