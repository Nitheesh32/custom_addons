
pipeline {
    agent any

    environment {
        EC2_HOST = credentials('ec2-instance')
        EC2_USER = credentials('ec2-user')
        CUSTOM_ADDONS_PATH = credentials('addons-path')
    }

    stages {

        stage('Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/Nitheesh32/custom_addons.git'
            }
        }

        stage('Test') {
            steps {
                echo 'Testing...'
                bat 'python -m compileall .'
                echo 'Test completed.'
            }
        }

        stage('Deploy') {
            steps {
                echo 'Deploying using WSL and rsync...'

                withCredentials([
                    sshUserPrivateKey(
                        credentialsId: 'EC2_SSH_PRIVATE_KEY',
                        keyFileVariable: 'SSH_PRIVATE_KEY',
                        usernameVariable: 'SSH_USERNAME'
                    )
                ]) {

                    script {

                        def wslKeyPath = bat(
                            script: '@wsl -d Ubuntu-24.04 -- wslpath -u "%SSH_PRIVATE_KEY%"',
                            returnStdout: true
                        ).trim()

                        withEnv(["WSL_KEY=${wslKeyPath}"]) {

                            bat '''
                            wsl -d Ubuntu-24.04 -- bash -lc "mkdir -p ~/.ssh && chmod 700 ~/.ssh"

                            wsl -d Ubuntu-24.04 -- bash -lc "cp \\"$WSL_KEY\\" ~/.ssh/ec2-key && chmod 600 ~/.ssh/ec2-key"

                            wsl -d Ubuntu-24.04 -- bash -lc "ssh -i ~/.ssh/ec2-key -o StrictHostKeyChecking=no %EC2_USER%@%EC2_HOST% 'mkdir -p %CUSTOM_ADDONS_PATH%'"

                            wsl -d Ubuntu-24.04 -- bash -lc "rsync -avz --delete -e 'ssh -i ~/.ssh/ec2-key -o StrictHostKeyChecking=no' custom_addons/ %EC2_USER%@%EC2_HOST%:%CUSTOM_ADDONS_PATH%/"

                            wsl -d Ubuntu-24.04 -- bash -lc "ssh -i ~/.ssh/ec2-key -o StrictHostKeyChecking=no %EC2_USER%@%EC2_HOST% 'sudo systemctl restart odoo-server'"

                            wsl -d Ubuntu-24.04 -- bash -lc "rm -f ~/.ssh/ec2-key"
                            '''
                        }
                    }
                }
            }
        }
    }
}
