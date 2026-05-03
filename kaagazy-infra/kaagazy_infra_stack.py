from typing import Any, cast

from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    RemovalPolicy,
    aws_ec2 as ec2,
    aws_rds as rds,
    aws_s3 as s3,
    aws_cognito as cognito,
    aws_appsync as appsync,
    aws_lambda as _lambda,
    aws_iam as iam,
)


class KaagazyInfraStack(cdk.Stack):
    """
    Sprint 1 Infra:
    - VPC (Public + Private Isolated)
    - Aurora PostgreSQL Serverless v2
    - S3 Buckets
    - Cognito User Pool + groups
    - AppSync API using Cognito auth
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs: Any) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # 1. VPC
        vpc = ec2.Vpc(
            self,
            "KaagazyVpc",
            max_azs=2,
            nat_gateways=0,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="private-iso",
                    subnet_type=ec2.SubnetType.PRIVATE_ISOLATED,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
            ],
        )

        # 2. Aurora PostgreSQL Serverless v2 (with generated secret)
        credentials = rds.Credentials.from_generated_secret(
            username="kaagazy_admin"
        )

        aurora_engine = rds.DatabaseClusterEngine.aurora_postgres(
            version=rds.AuroraPostgresEngineVersion.VER_16_4
        )

        aurora_cluster = rds.DatabaseCluster(
            self,
            "KaagazyAuroraCluster",
            engine=aurora_engine,
            credentials=credentials,
            default_database_name="kaagazy_emr",
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_ISOLATED
            ),
            writer=rds.ClusterInstance.serverless_v2(
                "WriterInstance",
                publicly_accessible=False,
            ),
            readers=[],
            serverless_v2_min_capacity=0.5,
            serverless_v2_max_capacity=2,
            enable_data_api=True,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # 3. S3 buckets
        audio_bucket = s3.Bucket(
            self,
            "KaagazyAudioBucket",
            auto_delete_objects=True,
            removal_policy=RemovalPolicy.DESTROY,
        )

        exports_bucket = s3.Bucket(
            self,
            "KaagazyExportsBucket",
            auto_delete_objects=True,
            removal_policy=RemovalPolicy.DESTROY,
        )

        docs_bucket = s3.Bucket(
            self,
            "KaagazyDocsBucket",
            auto_delete_objects=True,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # 4. Cognito User Pool + groups
        user_pool = cognito.UserPool(
            self,
            "KaagazyUserPool",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=False,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
        )

        # Cognito domain for hosted UI (OAuth redirects)
        user_pool.add_domain(
            "KaagazyCognitoDomain",
            cognito_domain=cognito.CognitoDomainOptions(
                domain_prefix="kaagazy-emr",
            ),
        )

        # Google identity provider
        google_provider = cognito.UserPoolIdentityProviderGoogle(
            self,
            "GoogleProvider",
            user_pool=user_pool,
            client_id="GOOGLE_CLIENT_ID_PLACEHOLDER",
            client_secret_value=cdk.SecretValue.plain_text(
                "GOOGLE_CLIENT_SECRET_PLACEHOLDER"
            ),
            scopes=["openid", "email", "profile"],
            attribute_mapping=cognito.AttributeMapping(
                email=cognito.ProviderAttribute.GOOGLE_EMAIL,
                given_name=cognito.ProviderAttribute.GOOGLE_GIVEN_NAME,
                family_name=cognito.ProviderAttribute.GOOGLE_FAMILY_NAME,
            ),
        )

        user_pool_client = cognito.UserPoolClient(
            self,
            "KaagazyUserPoolClient",
            user_pool=user_pool,
            generate_secret=False,
            auth_flows=cognito.AuthFlow(
                user_password=True,        # allows USER_PASSWORD_AUTH
                user_srp=True,
                admin_user_password=True,
            ),
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(authorization_code_grant=True),
                scopes=[
                    cognito.OAuthScope.OPENID,
                    cognito.OAuthScope.EMAIL,
                    cognito.OAuthScope.PROFILE,
                ],
                callback_urls=["http://localhost:3000/login"],
                logout_urls=["http://localhost:3000/login"],
            ),
            supported_identity_providers=[
                cognito.UserPoolClientIdentityProvider.COGNITO,
                cognito.UserPoolClientIdentityProvider.GOOGLE,
            ],
        )
        # Ensure Google provider is created before the client references it
        user_pool_client.node.add_dependency(google_provider)

        doctor_group = cognito.CfnUserPoolGroup(
            self,
            "DoctorGroup",
            user_pool_id=user_pool.user_pool_id,
            group_name="Doctor",
        )

        receptionist_group = cognito.CfnUserPoolGroup(
            self,
            "ReceptionistGroup",
            user_pool_id=user_pool.user_pool_id,
            group_name="Receptionist",
        )

        admin_group = cognito.CfnUserPoolGroup(
            self,
            "AdminGroup",
            user_pool_id=user_pool.user_pool_id,
            group_name="Admin",
        )

        # 5. AppSync API using Cognito auth
        api = appsync.GraphqlApi(
            self,
            "KaagazyGraphqlApi",
            name="KaagazyEmrApi",
            definition=appsync.Definition.from_file("schema.graphql"),
            authorization_config=appsync.AuthorizationConfig(
                default_authorization=appsync.AuthorizationMode(
                    authorization_type=appsync.AuthorizationType.USER_POOL,
                    user_pool_config=appsync.UserPoolConfig(
                        user_pool=user_pool,
                    ),
                )
            ),
            xray_enabled=True,
            log_config=appsync.LogConfig(
                field_log_level=appsync.FieldLogLevel.ALL,
            ),
        )

        # Small health check query using NONE data source
        none_ds = api.add_none_data_source("NoneDataSource")

        none_ds.create_resolver(
            "HealthResolver",
            type_name="Query",
            field_name="_health",
            request_mapping_template=appsync.MappingTemplate.from_string(
                '{"version": "2017-02-28", "payload": {}}'
            ),
            response_mapping_template=appsync.MappingTemplate.from_string('"ok"'),
        )

                # 6. Auth Lambda for signUp and signIn
        auth_lambda = _lambda.Function(
            self,
            "AuthServiceLambda",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="handler.handler",
            code=_lambda.Code.from_asset("lambda/auth_service"),
            environment={
                "USER_POOL_ID": user_pool.user_pool_id,
                "USER_POOL_CLIENT_ID": user_pool_client.user_pool_client_id,
            },
        )

        # Allow Lambda to manage Cognito users in this pool
        auth_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "cognito-idp:AdminCreateUser",
                    "cognito-idp:AdminSetUserPassword",
                    "cognito-idp:AdminAddUserToGroup",
                    "cognito-idp:AdminListGroupsForUser",
                    "cognito-idp:InitiateAuth",
                ],
                resources=[user_pool.user_pool_arn],
            )
        )

        #AppSync Lambda data source
        auth_ds = api.add_lambda_data_source(
         "AuthLambdaDataSource",
            cast(_lambda.IFunction, auth_lambda),
        )


        # GraphQL resolvers for auth mutations
        auth_ds.create_resolver(
            "SignUpResolver",
            type_name="Mutation",
            field_name="signUp",
        )

        auth_ds.create_resolver(
            "SignInResolver",
            type_name="Mutation",
            field_name="signIn",
        )


        # 7. Outputs
        cdk.CfnOutput(
            self,
            "AuroraClusterArn",
            value=aurora_cluster.cluster_arn,
        )

        if aurora_cluster.secret is not None:
            cdk.CfnOutput(
                self,
                "AuroraSecretArn",
                value=aurora_cluster.secret.secret_arn,
            )

        cdk.CfnOutput(
            self,
            "AudioBucket",
            value=audio_bucket.bucket_name,
        )
        cdk.CfnOutput(
            self,
            "ExportsBucket",
            value=exports_bucket.bucket_name,
        )
        cdk.CfnOutput(
            self,
            "DocsBucket",
            value=docs_bucket.bucket_name,
        )

        cdk.CfnOutput(
            self,
            "UserPoolId",
            value=user_pool.user_pool_id,
        )
        cdk.CfnOutput(
            self,
            "UserPoolClientId",
            value=user_pool_client.user_pool_client_id,
        )
        cdk.CfnOutput(
            self,
            "GraphqlApiUrl",
            value=api.graphql_url,
        )
        cdk.CfnOutput(
            self,
            "GraphqlApiId",
            value=api.api_id,
        )
