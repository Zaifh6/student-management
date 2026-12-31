// Jenkins CI/CD pipeline.
//   Any branch:  checkout, install, build, test, Docker build.
//   main only:   also publish to Docker Hub, deploy to Azure and verify.
// Recovery: on main, "Build with Parameters" and enter an existing image tag.
pipeline {
    agent { label 'docker' }

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    parameters {
        string(name: 'ROLLBACK_TAG', defaultValue: '', trim: true,
               description: 'Recovery only: existing image tag to redeploy. Leave empty for a normal build.')
    }

    environment {
        IMAGE = "docker.io/${env.DOCKERHUB_USERNAME}/student-management"
        // Keep sign-ins inside this build's temporary folder, not in the agent's home.
        DOCKER_CONFIG = "${env.WORKSPACE_TMP}/docker"
        AZURE_CONFIG_DIR = "${env.WORKSPACE_TMP}/azure"
    }

    stages {
        stage('Source Code Checkout') {
            steps {
                checkout scm
                script {
                    env.COMMIT = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = params.ROLLBACK_TAG ?: "jenkins-${env.BUILD_NUMBER}-${env.COMMIT.take(7)}"
                    currentBuild.description = env.IMAGE_TAG
                }
            }
        }

        stage('Dependency Installation') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/pip install --quiet --disable-pip-version-check -r requirements-dev.txt
                '''
            }
        }

        stage('Build') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                sh '''
                    .venv/bin/python -m compileall -q app wsgi.py
                    .venv/bin/ruff check .
                '''
            }
        }

        stage('Testing') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                sh '.venv/bin/pytest --junitxml=test-results/pytest.xml'
            }
            post {
                always { junit 'test-results/pytest.xml' }
            }
        }

        stage('Docker Build') {
            when { expression { !params.ROLLBACK_TAG } }
            steps {
                // Azure App Service runs x86-64 images. An ARM Mac builds ARM by default.
                sh '''
                    docker buildx build --platform linux/amd64 --load --progress plain \
                        --build-arg APP_VERSION="$IMAGE_TAG" \
                        --build-arg GIT_COMMIT="$COMMIT" \
                        --build-arg BUILT_BY=Jenkins \
                        --tag "$IMAGE:$IMAGE_TAG" .
                    scripts/smoke-test.sh "$IMAGE:$IMAGE_TAG" "$IMAGE_TAG"
                '''
            }
        }

        stage('Image Publishing') {
            when { branch 'main'; expression { !params.ROLLBACK_TAG } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'HUB_USER', passwordVariable: 'HUB_TOKEN')]) {
                    // An upload can drop on a slow connection. A new attempt sends only what is missing.
                    retry(3) {
                        sh '''
                            echo "$HUB_TOKEN" | docker login --username "$HUB_USER" --password-stdin
                            docker push --quiet "$IMAGE:$IMAGE_TAG"
                        '''
                    }
                }
            }
        }

        stage('Deployment') {
            when { branch 'main' }
            steps {
                withCredentials([
                    usernamePassword(credentialsId: 'azure-service-principal',
                        usernameVariable: 'AZ_CLIENT_ID', passwordVariable: 'AZ_CLIENT_SECRET'),
                    string(credentialsId: 'azure-tenant-id', variable: 'AZ_TENANT_ID')
                ]) {
                    sh '''
                        docker manifest inspect "$IMAGE:$IMAGE_TAG" > /dev/null
                        az login --service-principal --username "$AZ_CLIENT_ID" \
                            --password="$AZ_CLIENT_SECRET" --tenant "$AZ_TENANT_ID" --output none
                        az webapp config container set \
                            --resource-group "$AZURE_RESOURCE_GROUP" --name "$AZURE_WEBAPP_NAME" \
                            --container-image-name "$IMAGE:$IMAGE_TAG" --output none
                    '''
                }
            }
        }

        stage('Verification') {
            when { branch 'main' }
            steps {
                sh 'scripts/verify-deployment.sh "$AZURE_WEBAPP_URL" "$IMAGE_TAG"'
            }
        }
    }

    post {
        success { echo "Pipeline passed for ${env.IMAGE_TAG}" }
        failure { echo 'Pipeline FAILED. Open the red stage above to read its log.' }
        always {
            // Remove sign-ins and the local copy of the image.
            sh '''
                rm -rf "$DOCKER_CONFIG" "$AZURE_CONFIG_DIR"
                docker image rm "$IMAGE:$IMAGE_TAG" > /dev/null 2>&1 || true
            '''
        }
    }
}
