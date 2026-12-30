package com.ebrms.user;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.when;

import com.ebrms.common.ConflictException;
import com.ebrms.security.JwtService;
import com.ebrms.user.AuthDtos.AuthResponse;
import com.ebrms.user.AuthDtos.LoginRequest;
import com.ebrms.user.AuthDtos.RegisterRequest;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.crypto.password.PasswordEncoder;

@ExtendWith(MockitoExtension.class)
class AuthServiceTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private PasswordEncoder passwordEncoder;

    @Mock
    private JwtService jwtService;

    @InjectMocks
    private AuthService authService;

    @Test
    void registerRejectsDuplicateUsername() {
        RegisterRequest request = new RegisterRequest(
                "ali", "ali@example.com", "Ali Hassan", "07701234567", "StrongPass123");
        when(userRepository.existsByUsername("ali")).thenReturn(true);

        assertThrows(ConflictException.class, () -> authService.register(request));
    }

    @Test
    void loginReturnsJwtForValidCredentials() {
        User user = new User();
        user.setUsername("ali");
        user.setPasswordHash("hash");
        user.setRole(User.Role.CUSTOMER);
        user.setStatus(User.Status.ACTIVE);
        user.setFullName("Ali Hassan");
        user.setEmail("ali@example.com");
        user.setPhone("07701234567");

        when(userRepository.findByUsername("ali")).thenReturn(Optional.of(user));
        when(passwordEncoder.matches("StrongPass123", "hash")).thenReturn(true);
        when(jwtService.generateToken(user)).thenReturn("test-token");
        when(jwtService.getExpirationSeconds()).thenReturn(3600L);

        AuthResponse response = authService.login(new LoginRequest("ali", "StrongPass123"));

        assertEquals("test-token", response.token());
        assertEquals("Bearer", response.tokenType());
        assertEquals("CUSTOMER", response.user().role());
    }

    @Test
    void loginRejectsWrongPassword() {
        User user = new User();
        user.setUsername("ali");
        user.setPasswordHash("hash");
        user.setRole(User.Role.CUSTOMER);
        user.setStatus(User.Status.ACTIVE);

        when(userRepository.findByUsername("ali")).thenReturn(Optional.of(user));
        when(passwordEncoder.matches("wrong", "hash")).thenReturn(false);

        assertThrows(BadCredentialsException.class,
                () -> authService.login(new LoginRequest("ali", "wrong")));
    }
}
