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
                git branch: 'main', url: 'https://github.com/Nitheesh32/custom_addons.git'
            }
        }
        stage('Test') {
            steps {
                echo 'Testing...'
                sh 'python -m compileall .'
                echo 'Test completed.'
            }
        }
        stage('Deploy') {
            steps {
                echo 'Deploying...'
                withCredentials([string(credentialsId: 'EC2_SSH_PRIVATE_KEY', variable: 'SSH_PRIVATE_KEY')]) {
                    sh '''
                        set +x
                        set -eu
                        umask 077
                        key_file="$(mktemp)"
                        trap 'rm -f "$key_file"' EXIT
                        printf '%s\\n' "$SSH_PRIVATE_KEY" > "$key_file"
                        rsync -az -e "ssh -i $key_file -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes" custom_addons/ "$EC2_USER@$EC2_HOST:$CUSTOM_ADDONS_PATH/"
                        ssh -i "$key_file" -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes "$EC2_USER@$EC2_HOST" "systemctl restart your-service"
                    '''
                }
            }
        }
    }
}
