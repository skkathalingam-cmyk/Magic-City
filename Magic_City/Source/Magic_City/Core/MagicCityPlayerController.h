#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "InputActionValue.h"
#include "MagicCityPlayerController.generated.h"

class UInputMappingContext;
class UInputAction;

UCLASS()
class MAGIC_CITY_API AMagicCityPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AMagicCityPlayerController();

	UFUNCTION(Exec)
	void DumpAnimInfo();

	UFUNCTION(Exec)
	void StripHipsRootMotion();

protected:
	virtual void BeginPlay() override;
	virtual void PlayerTick(float DeltaTime) override;
	virtual void SetupInputComponent() override;

	void BuildDefaultInputContextIfNeeded();

	void HandleMove(const FInputActionValue& Value);
	void HandleLook(const FInputActionValue& Value);
	void HandleJumpStarted();
	void HandleJumpStopped();
	void HandleSprintStarted();
	void HandleSprintStopped();
	void HandleCrouchPressed();

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MagicCity|Input")
	TObjectPtr<UInputMappingContext> OnFootMappingContext;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MagicCity|Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MagicCity|Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MagicCity|Input")
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MagicCity|Input")
	TObjectPtr<UInputAction> SprintAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MagicCity|Input")
	TObjectPtr<UInputAction> CrouchAction;

private:
	float TimeSinceLastLookInput = 10.0f;
};
