// src/amplifyConfig.ts
import { Amplify } from "aws-amplify";

const isLocalhost = ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);

const redirectUrl = isLocalhost
  ? "http://localhost:3000/login"
  : `${window.location.origin}/login`;

// Cognito configuration — values injected via environment variables (REACT_APP_*)
// Defaults are provided for local development only.
const userPoolId = process.env.REACT_APP_COGNITO_POOL_ID || "ap-south-1_SFPwNJ7W5";
const userPoolClientId = process.env.REACT_APP_COGNITO_CLIENT_ID || "58bt4t5dljpmsnblteca010dd3";
const oauthDomain = process.env.REACT_APP_COGNITO_DOMAIN || "kaagazy-emr.auth.ap-south-1.amazoncognito.com";

Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId,
      userPoolClientId,

      loginWith: {
        email: true,
        oauth: {
          domain: oauthDomain,
          scopes: ["openid", "email", "profile"],
          redirectSignIn: [redirectUrl],
          redirectSignOut: [redirectUrl],
          responseType: "code",
        },
      },

      signUpVerificationMethod: "code",
      userAttributes: {
        email: { required: true },
      },
    },
  },
} as any);
