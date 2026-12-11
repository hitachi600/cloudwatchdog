import {
  AuthenticationDetails,
  CognitoUser,
  CognitoUserAttribute,
  CognitoUserPool,
} from 'amazon-cognito-identity-js';

export interface AuthConfig {
  auth_mode: 'local' | 'cognito';
  aws_region: string;
  cognito_user_pool_id: string;
  cognito_client_id: string;
}

function getPool(cfg: AuthConfig): CognitoUserPool {
  return new CognitoUserPool({
    UserPoolId: cfg.cognito_user_pool_id,
    ClientId: cfg.cognito_client_id,
  });
}

export function cognitoSignIn(cfg: AuthConfig, email: string, password: string): Promise<string> {
  const pool = getPool(cfg);
  const user = new CognitoUser({ Username: email, Pool: pool });
  const details = new AuthenticationDetails({ Username: email, Password: password });
  return new Promise((resolve, reject) => {
    user.authenticateUser(details, {
      onSuccess: (session) => resolve(session.getIdToken().getJwtToken()),
      onFailure: (err) => reject(new Error(err?.message || 'Cognito sign-in failed')),
    });
  });
}

export function cognitoSignUp(
  cfg: AuthConfig,
  email: string,
  password: string,
  fullName: string,
  companyName: string
): Promise<{ userConfirmed: boolean }> {
  const pool = getPool(cfg);
  const attrs = [
    new CognitoUserAttribute({ Name: 'email', Value: email }),
    new CognitoUserAttribute({ Name: 'name', Value: fullName }),
  ];
  if (companyName.trim()) {
    attrs.push(new CognitoUserAttribute({ Name: 'custom:company_name', Value: companyName.trim() }));
  }
  return new Promise((resolve, reject) => {
    pool.signUp(email, password, attrs, [], (err, result) => {
      if (err || !result) {
        reject(new Error(err?.message || 'Cognito registration failed'));
        return;
      }
      resolve({ userConfirmed: Boolean(result.userConfirmed) });
    });
  });
}

export function cognitoConfirmSignUp(cfg: AuthConfig, email: string, code: string): Promise<void> {
  const pool = getPool(cfg);
  const user = new CognitoUser({ Username: email, Pool: pool });
  return new Promise((resolve, reject) => {
    user.confirmRegistration(code.trim(), true, (err) => {
      if (err) {
        reject(new Error(err?.message || 'Verification code invalid'));
        return;
      }
      resolve();
    });
  });
}

export function cognitoForgotPassword(cfg: AuthConfig, email: string): Promise<void> {
  const pool = getPool(cfg);
  const user = new CognitoUser({ Username: email, Pool: pool });
  return new Promise((resolve, reject) => {
    user.forgotPassword({
      onSuccess: () => resolve(),
      onFailure: (err) => reject(new Error(err?.message || 'Failed sending reset code')),
    });
  });
}

export function cognitoConfirmPassword(
  cfg: AuthConfig,
  email: string,
  code: string,
  newPassword: string
): Promise<void> {
  const pool = getPool(cfg);
  const user = new CognitoUser({ Username: email, Pool: pool });
  return new Promise((resolve, reject) => {
    user.confirmPassword(code.trim(), newPassword, {
      onSuccess: () => resolve(),
      onFailure: (err) => reject(new Error(err?.message || 'Password reset failed')),
    });
  });
}

export function cognitoGetValidIdToken(cfg: AuthConfig): Promise<string | null> {
  if (cfg.auth_mode !== 'cognito' || !cfg.cognito_user_pool_id || !cfg.cognito_client_id) {
    return Promise.resolve(null);
  }
  const current = getPool(cfg).getCurrentUser();
  if (!current) return Promise.resolve(null);
  return new Promise((resolve) => {
    current.getSession((err: Error | null, session: { isValid: () => boolean; getIdToken: () => { getJwtToken: () => string } } | null) => {
      if (err || !session || !session.isValid()) {
        resolve(null);
        return;
      }
      resolve(session.getIdToken().getJwtToken());
    });
  });
}

export function cognitoSignOut(cfg: AuthConfig): void {
  if (cfg.auth_mode !== 'cognito' || !cfg.cognito_user_pool_id || !cfg.cognito_client_id) return;
  const current = getPool(cfg).getCurrentUser();
  if (current) {
    current.signOut();
  }
}
