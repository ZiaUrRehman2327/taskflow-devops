// ============================================================
// Jenkins CI/CD pipeline for TaskFlow
// Stages: Checkout -> Install -> Build -> Test -> Docker Build
//         -> Push to Docker Hub -> Deploy to Azure -> Verify
// Trigger: GitHub webhook (via ngrok) or Poll SCM every 2 minutes.
// Rollback: "Build with Parameters" and enter ROLLBACK_TAG.
// Credentials are stored in Jenkins (never in this file):
//   dockerhub-creds         (Username with password: Docker Hub user + access token)
//   azure-client-id         (Secret text)
//   azure-client-secret     (Secret text)
//   azure-tenant-id         (Secret text)
//   azure-subscription-id   (Secret text)
// ============================================================
pipeline {
    agent any

    parameters {
        string(name: 'ROLLBACK_TAG', defaultValue: '',
               description: 'Leave empty for a normal build. Enter an old tag (e.g. jenkins-5) to redeploy it.')
    }

    triggers {
        githubPush()             // fires when GitHub webhook reaches Jenkins
        pollSCM('H/2 * * * *')   // backup trigger: check GitHub every ~2 minutes
    }

    environment {
        DOCKERHUB_USER  = 'ziaur123'                        // Docker Hub username
        IMAGE_NAME      = "${DOCKERHUB_USER}/taskflow"
        IMAGE_TAG       = "jenkins-${BUILD_NUMBER}"
        AZURE_WEBAPP    = 'zia-taskflow-cc'                // <-- your Azure Web App name (change if you used another)
        AZURE_RG        = 'rg-cc-project'
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    stages {
        stage('1. Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --oneline'
            }
        }

        stage('2. Install Dependencies') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('3. Build') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                sh '. .venv/bin/activate && python -m py_compile app.py && echo "Build OK"'
            }
        }

        stage('4. Test') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                sh '. .venv/bin/activate && python -m pytest -v --junitxml=test-results.xml tests'
            }
            post {
                always { junit 'test-results.xml' }
            }
        }

        stage('5. Docker Build') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                sh 'docker build --build-arg APP_VERSION=$IMAGE_TAG -t $IMAGE_NAME:$IMAGE_TAG -t $IMAGE_NAME:latest .'
            }
        }

        stage('6. Push to Docker Hub') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                                  usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker push $IMAGE_NAME:$IMAGE_TAG
                        docker push $IMAGE_NAME:latest
                        docker logout
                    '''
                }
            }
        }

        stage('7. Deploy to Azure') {
            steps {
                script {
                    env.DEPLOY_TAG = params.ROLLBACK_TAG ?: env.IMAGE_TAG
                }
                withCredentials([
                    string(credentialsId: 'azure-client-id',       variable: 'AZ_CLIENT_ID'),
                    string(credentialsId: 'azure-client-secret',   variable: 'AZ_CLIENT_SECRET'),
                    string(credentialsId: 'azure-tenant-id',       variable: 'AZ_TENANT_ID'),
                    string(credentialsId: 'azure-subscription-id', variable: 'AZ_SUBSCRIPTION_ID')
                ]) {
                    sh '''
                        echo "Deploying $IMAGE_NAME:$DEPLOY_TAG to $AZURE_WEBAPP"
                        az login --service-principal -u "$AZ_CLIENT_ID" -p "$AZ_CLIENT_SECRET" --tenant "$AZ_TENANT_ID" --output none
                        az account set --subscription "$AZ_SUBSCRIPTION_ID"
                        az webapp config container set --name "$AZURE_WEBAPP" --resource-group "$AZURE_RG" \
                            --container-image-name "docker.io/$IMAGE_NAME:$DEPLOY_TAG" --output none
                        az webapp config appsettings set --name "$AZURE_WEBAPP" --resource-group "$AZURE_RG" \
                            --settings APP_VERSION="$DEPLOY_TAG" DEPLOYED_BY="jenkins" --output none
                        az webapp restart --name "$AZURE_WEBAPP" --resource-group "$AZURE_RG"
                    '''
                }
            }
        }

        stage('8. Verify Deployment') {
            steps {
                sh '''
                    URL="https://$(az webapp show -n "$AZURE_WEBAPP" -g "$AZURE_RG" --query defaultHostName -o tsv)"
                    echo "App URL: $URL"
                    for i in $(seq 1 30); do
                        BODY=$(curl -s --max-time 20 "$URL/health" || true)
                        echo "Attempt $i: $BODY"
                        if echo "$BODY" | grep -q "$DEPLOY_TAG"; then
                            echo "Deployment verified: $URL is serving $DEPLOY_TAG"
                            exit 0
                        fi
                        sleep 15
                    done
                    echo "App did not serve the new version in time"
                    exit 1
                '''
            }
        }
    }

    post {
        always {
            sh 'az logout || true'
        }
        success { echo "SUCCESS: ${env.DEPLOY_TAG} is live on Azure" }
        failure { echo 'FAILED: open the red stage above and read its log' }
    }
}
