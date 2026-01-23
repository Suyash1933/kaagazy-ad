// src/amplifyConfig.ts
import { Amplify } from "aws-amplify";

// New-style v6 Auth configuration with Cognito user pool + OAuth
const awsConfig = {
  Auth: {
    // Region for this Auth resource
    region: "ap-south-1",

    Cognito: {
      // User pool settings
      userPoolId: "ap-south-1_SFPwNJ7W5",
      userPoolClientId: "58bt4t5dljpmsnblteca010dd3",

      // We are NOT using an Identity Pool right now, so we deliberately
      // do NOT set identityPoolId here. The runtime is fine with that.

      // How users sign in
      loginWith: {
        email: true,
        oauth: {
          domain: "kaagazy-emr.auth.ap-south-1.amazoncognito.com",

          // v6 uses `scopes` (plural)
          scopes: ["openid", "email", "profile"],

          // Must match the callback / sign out URLs in the Cognito app client
          redirectSignIn: ["http://localhost:3000/login"],
          redirectSignOut: ["http://localhost:3000/login"],

          responseType: "code", // Authorization code grant
        },
      },

      // Sign up behaviour
      signUpVerificationMethod: "code",
      userAttributes: {
        email: { required: true },
      },
    },
  },
} as const;

// TS: our awsConfig is structurally correct for v6, but the library types
//     currently require identityPoolId as well. Casting to `any` here
//     bypasses that overly-strict intersection without affecting runtime.
Amplify.configure(awsConfig as any);

export default awsConfig;
