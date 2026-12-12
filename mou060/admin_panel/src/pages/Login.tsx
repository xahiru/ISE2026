// ERBS Admin Dashboard - Login Page
import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Bike, Mail, Lock, Eye, EyeOff } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { AuthLayout } from '../components/layout/Layout';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { loginSchema, type LoginFormData } from '../utils/validation';
import { useAuth } from '../hooks/useAuth';

export const Login = () => {
  const [showPassword, setShowPassword] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: Location })?.from?.pathname || '/';

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFormData) => {
    try {
      await login(data.email, data.password);
      toast.success('Welcome back!');
      navigate(from, { replace: true });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Login failed. Please check your credentials.';
      toast.error(message);
    }
  };

  return (
    <AuthLayout>
      <div className="bg-[var(--color-white)] rounded-[var(--radius-xl)] border border-[var(--color-border)] p-8 shadow-[var(--shadow-sm)]">
        {/* Logo */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-6">
            <div className="w-12 h-12 rounded-xl bg-[var(--color-primary-pink)] flex items-center justify-center">
              <Bike className="w-7 h-7 text-white" />
            </div>
            <span className="font-bold text-2xl text-[var(--color-primary-text)]">ERBS Admin</span>
          </Link>
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Sign in to your account</h1>
          <p className="text-[var(--color-secondary-text)] mt-2">Enter your credentials to access the dashboard</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
          {/* Email */}
          <div>
            <Input
              {...register('email')}
              type="email"
              label="Email Address"
              placeholder="admin@erbs.com"
              error={errors.email?.message}
              leftIcon={<Mail className="w-5 h-5" />}
              autoComplete="email"
              disabled={isSubmitting}
            />
          </div>

          {/* Password */}
          <div>
            <Input
              {...register('password')}
              type={showPassword ? 'text' : 'password'}
              label="Password"
              placeholder="Enter your password"
              error={errors.password?.message}
              leftIcon={<Lock className="w-5 h-5" />}
              rightIcon={
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="text-[var(--color-tertiary-text)] hover:text-[var(--color-primary-text)]"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              }
              autoComplete="current-password"
              disabled={isSubmitting}
            />
          </div>

          {/* Error Message */}
          {/* Form level errors would go here */}

          {/* Submit Button */}
          <Button type="submit" fullWidth isLoading={isSubmitting} size="lg">
            Sign In
          </Button>
        </form>

        {/* Footer */}
        <div className="mt-6 text-center">
          <p className="text-sm text-[var(--color-secondary-text)]">
            Need help?{' '}
            <Link to="#" className="text-[var(--color-primary-pink)] hover:underline font-medium">
              Contact support
            </Link>
          </p>
        </div>
      </div>
    </AuthLayout>
  );
};