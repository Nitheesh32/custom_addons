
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
                    # Verify private key file
                    if (-not (Test-Path $keyFile)) {
                        throw "SSH private key file not found: $keyFile"
                    }

                    # Restrict private key permissions using Windows icacls
                    $icacls = "$env:WINDIR\\System32\\icacls.exe"

                    if (-not (Test-Path $icacls)) {
                        throw "icacls.exe not found at: $icacls"
                    }

                    $currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

                    Write-Host "Configuring private key permissions for $currentUser..."

                    & $icacls $keyFile /inheritance:r
                    if ($LASTEXITCODE -ne 0) {
                        throw "Failed to remove inherited private key permissions"
                    }

                    & $icacls $keyFile /grant:r "$($currentUser):(R)"
                    if ($LASTEXITCODE -ne 0) {
                        throw "Failed to set private key permissions"
                    }

                    Write-Host "Private key permissions updated."

                    # SSH options
                    $sshOptions = @(
                        "-i", $keyFile,
                        "-o", "IdentitiesOnly=yes",
                        "-o", "StrictHostKeyChecking=no",
                        "-o", "UserKnownHostsFile=NUL"
                    )

                    $remote = "$($env:EC2_USER)@$($env:EC2_HOST)"

                    # Test SSH connection
                    Write-Host "Testing SSH connection..."

                    & ssh @sshOptions $remote "whoami"

                    if ($LASTEXITCODE -ne 0) {
                        throw "SSH connection failed"
                    }

                    # Create remote addons directory
                    Write-Host "Creating remote addons directory..."

                    & ssh @sshOptions $remote "mkdir -p '$($env:CUSTOM_ADDONS_PATH)'"

                    if ($LASTEXITCODE -ne 0) {
                        throw "Failed to create remote addons directory"
                    }

                    # Transfer addons using rsync
                    Write-Host "Transferring addons..."

                    & rsync -avz `
                        -e "ssh -i `"$keyFile`" -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL" `
                        "custom_addons/" `
                        "${remote}:$($env:CUSTOM_ADDONS_PATH)/"

                    if ($LASTEXITCODE -ne 0) {
                        throw "Rsync deployment failed"
                    }

                    # Restart Odoo
                    Write-Host "Restarting Odoo service..."

                    & ssh @sshOptions $remote "sudo systemctl restart odoo-server"

                    if ($LASTEXITCODE -ne 0) {
                        throw "Failed to restart Odoo service"
                    }

                    Write-Host "Deployment completed successfully."
                }
                finally {
                    Write-Host "Deployment stage finished."
                }
            '''
        }
    }
}


    }
}
