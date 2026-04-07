import os
import shutil
import git
import stat

def setup_workspace(workspace_dir="workspace"):
    """Ensures the workspace directory exists."""
    if not os.path.exists(workspace_dir):
        os.makedirs(workspace_dir)
    return workspace_dir

def remove_readonly(func, path, excinfo):
    """
    Error handler for shutil.rmtree to handle Windows read-only files.
    Changes the file permission to writeable, then tries to delete it again.
    """
    os.chmod(path, stat.S_IWRITE)
    func(path)

def clone_repository(git_url: str, workspace_dir: str = "workspace") -> str:
    """
    Clones a Git repository into the workspace directory.
    Cleans up the directory if the repository was already cloned previously.
    
    Returns:
        The exact folder path where the code was downloaded.
    """
    try:
        setup_workspace(workspace_dir)
        
        # Extract the repo name from the URL (e.g., 'legacy-app' from 'github.com/user/legacy-app.git')
        repo_name = git_url.rstrip('/').split('/')[-1]
        if repo_name.endswith('.git'):
            repo_name = repo_name[:-4]
            
        repo_path = os.path.join(workspace_dir, repo_name)
        
        # If the folder already exists from a previous run, delete it for a fresh start
        if os.path.exists(repo_path):
            # We added 'onerror=remove_readonly' here so Windows doesn't block the deletion
            shutil.rmtree(repo_path, onerror=remove_readonly)
            
        # Clone the repo
        git.Repo.clone_from(git_url, repo_path)
        
        return repo_path
        
    except git.exc.GitCommandError as e:
        raise ValueError(f"Git Error: Failed to clone repository. Make sure the URL is public and valid.\nDetails: {e}")
    except Exception as e:
        raise RuntimeError(f"System Error while managing files: {e}")