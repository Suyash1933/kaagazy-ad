// src/amplifyConfig.ts
import { Amplify } from "aws-amplify";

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
          redirectSignIn: ["http://localhost:3000/login"],
          redirectSignOut: ["http://localhost:3000/login"],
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
