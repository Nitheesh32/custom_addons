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
                bat 'python -m compileall .'
                echo 'Test completed.'
            }
        }
        stage('Deploy') {
            steps {
                echo 'Deploying...'
                withCredentials([sshUserPrivateKey(credentialsId: 'EC2_SSH_PRIVATE_KEY',keyFileVariable: 'SSH_PRIVATE_KEY',usernameVariable: 'SSH_USERNAME')]) {
                    writeFile file: 'deploy.ps1', text: '''
                        $ErrorActionPreference = 'Stop'
                        $keyFile = Join-Path $env:TEMP ("odoo-deploy-{0}.key" -f [guid]::NewGuid().ToString())

                        try {
                            [System.IO.File]::WriteAllText($keyFile, $env:SSH_PRIVATE_KEY, [System.Text.Encoding]::ASCII)
                            $sshOptions = @( '-i', $keyFile, '-o', 'IdentitiesOnly=yes', '-o', 'StrictHostKeyChecking=no', '-o', 'UserKnownHostsFile=NUL')
                            $remote = "$($env:EC2_USER)@$($env:EC2_HOST)"

                            & ssh @sshOptions $remote "mkdir -p '$($env:CUSTOM_ADDONS_PATH)'"
                            if ($LASTEXITCODE -ne 0) {
                                throw "Failed to create remote custom addons directory (exit code $LASTEXITCODE)"
                            }

                            Get-ChildItem -Force 'custom_addons' | ForEach-Object {
                                & scp @sshOptions -r $_.FullName "${remote}:$($env:CUSTOM_ADDONS_PATH)/"
                                if ($LASTEXITCODE -ne 0) {
                                    throw "Failed to copy $($_.Name) to the EC2 instance (exit code $LASTEXITCODE)"
                                }
                            }

                            & ssh @sshOptions $remote 'systemctl restart your-service'
                            if ($LASTEXITCODE -ne 0) {
                                throw "Failed to restart the remote service (exit code $LASTEXITCODE)"
                            }
                        }
                        finally {
                            if (Test-Path -LiteralPath $keyFile) {
                                Remove-Item -LiteralPath $keyFile -Force
                            }
                        }
                    '''
                    bat 'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File deploy.ps1'
                }
            }
        }
    }
}
