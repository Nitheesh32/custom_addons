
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
                bat 'python -m compileall custom_addons'
                echo 'Test completed.'
            }
        }

        stage('Deploy') {
            steps {
                echo 'Deploying using Windows PowerShell and rsync...'

                withCredentials([
                    sshUserPrivateKey(
                        credentialsId: 'EC2_SSH_PRIVATE_KEY',
                        keyFileVariable: 'SSH_PRIVATE_KEY',
                        usernameVariable: 'SSH_USERNAME'
                    )
                ]) {

                    powershell '''
                        $ErrorActionPreference = 'Stop'

                        $keyFile = $env:SSH_PRIVATE_KEY

                        try {
                            if (-not (Test-Path $keyFile)) {
                                throw "SSH private key file not found"
                            }

                            $sshOptions = @(
                                "-i", $keyFile,
                                "-o", "IdentitiesOnly=yes",
                                "-o", "StrictHostKeyChecking=no"
                            )

                            $remote = "$($env:EC2_USER)@$($env:EC2_HOST)"

                            Write-Host "Creating remote addons directory..."

                            & ssh @sshOptions $remote "mkdir -p '$($env:CUSTOM_ADDONS_PATH)'"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Failed to create remote directory"
                            }

                            Write-Host "Transferring addons using rsync..."

                            & rsync -avz `
                                -e "ssh -i `"$keyFile`" -o StrictHostKeyChecking=no" `
                                "custom_addons/" `
                                "${remote}:$($env:CUSTOM_ADDONS_PATH)/"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Rsync deployment failed"
                            }

                            Write-Host "Restarting Odoo service..."

                            & ssh @sshOptions $remote "sudo systemctl restart odoo-server"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Odoo service restart failed"
                            }

                            Write-Host "Deployment completed successfully."
                        }
                        finally {
                            Write-Host "Deployment process finished."
                        }
                    '''
                }
            }
        }
    }
}
