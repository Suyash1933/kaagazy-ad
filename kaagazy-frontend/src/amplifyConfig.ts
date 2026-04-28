// src/amplifyConfig.ts
import { Amplify } from "aws-amplify";

const isLocalhost = window.location.hostname === "localhost";

const redirectUrl = isLocalhost
  ? "http://localhost:3000/login"
  : `${window.location.origin}/login`;

// Amplify v6 Auth configuration — Cognito User Pool + Google OAuth
Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId: "ap-south-1_SFPwNJ7W5",
      userPoolClientId: "58bt4t5dljpmsnblteca010dd3",

      loginWith: {
        email: true,
        oauth: {
          domain: "kaagazy-emr.auth.ap-south-1.amazoncognito.com",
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
